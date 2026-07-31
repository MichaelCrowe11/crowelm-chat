#!/usr/bin/env bash
# Idempotently create/update the `crowelm-chat` CONFIDENTIAL client in the Crowe ID
# `crowe` realm, so crowelm.com signs in with Crowe ID instead of its own local
# email/password. Modeled on crowe-cortex/scripts/create-crowe-cortex-client.sh.
#
# Differs from the cortex/cli clients in two ways that matter:
#
#   1. OWUI is a server-side app, so this is a CONFIDENTIAL client and there IS a
#      secret. It is written to a 0600 file and never echoed; only a fingerprint
#      prints, so the transcript stays clean.
#   2. Keycloak protocol mappers are per-client. The "crowe tier" mapper that emits
#      the `tier` claim was created on the crowe-cortex client and does NOT carry
#      over, so this script adds its own. Without it every token arrives with no
#      tier and OWUI's role gate denies everyone.
#
# Requires: gcloud authenticated with read access to project crowe-id secret
# kc-admin-pw. Admin tokens live ~60s and repeated password grants trip Keycloak's
# brute-force protection, so this makes exactly one.
set -euo pipefail

KC="https://id.crowelogic.com"
REALM="crowe"
CLIENT_ID="crowelm-chat"
SECRET_OUT="$HOME/.config/crowe/crowelm-chat-client-secret"

# The redirect OWUI actually sends. It builds this with
# request.url_for('oauth_login_callback'), and that handler carries two stacked
# decorators in backend/open_webui/main.py:2809-2811 where the INNER one registers
# first, so url_for resolves to the path commented "Legacy". Verified by replaying
# the same decorator stack against FastAPI rather than reasoning about it. The
# newer-looking /login/callback is registered too, so an upstream bump that flips
# the order does not silently break sign-in.
REDIRECT_LEGACY="https://crowelm.com/oauth/oidc/callback"
REDIRECT_CURRENT="https://crowelm.com/oauth/oidc/login/callback"

ADMIN_PW="$(gcloud secrets versions access latest --secret=kc-admin-pw --project=crowe-id)"

jq_get() { python3 -c "import sys,json;print(json.load(sys.stdin)$1)"; }

TOKEN="$(curl -fsS -X POST "$KC/realms/master/protocol/openid-connect/token" \
  -d grant_type=password -d client_id=admin-cli -d username=admin \
  --data-urlencode "password=$ADMIN_PW" | jq_get '["access_token"]')"
unset ADMIN_PW

read -r -d '' BODY <<JSON || true
{
  "clientId": "$CLIENT_ID",
  "name": "CroweLM Chat",
  "description": "crowelm.com — Open WebUI fork, server-side confidential client",
  "protocol": "openid-connect",
  "enabled": true,
  "publicClient": false,
  "standardFlowEnabled": true,
  "implicitFlowEnabled": false,
  "directAccessGrantsEnabled": false,
  "serviceAccountsEnabled": false,
  "frontchannelLogout": true,
  "redirectUris": ["$REDIRECT_LEGACY", "$REDIRECT_CURRENT"],
  "webOrigins": ["https://crowelm.com"],
  "attributes": {
    "post.logout.redirect.uris": "https://crowelm.com/*"
  }
}
JSON

EXISTING="$(curl -fsS -H "Authorization: Bearer $TOKEN" \
  "$KC/admin/realms/$REALM/clients?clientId=$CLIENT_ID")"

if [ "$EXISTING" = "[]" ]; then
  curl -fsS -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    "$KC/admin/realms/$REALM/clients" -d "$BODY"
  CID="$(curl -fsS -H "Authorization: Bearer $TOKEN" \
    "$KC/admin/realms/$REALM/clients?clientId=$CLIENT_ID" | jq_get '[0]["id"]')"
  echo "created client $CLIENT_ID ($CID)"
else
  CID="$(printf '%s' "$EXISTING" | jq_get '[0]["id"]')"
  curl -fsS -X PUT -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    "$KC/admin/realms/$REALM/clients/$CID" -d "$BODY"
  echo "updated existing client $CLIENT_ID ($CID)"
fi

# The tier mapper. user attribute crowe_tier (free/pro/enterprise) -> claim `tier`,
# which is what OWUI reads via OAUTH_ROLES_CLAIM. Reusing the estate's existing
# entitlement model rather than minting chat-only realm roles means access to the
# chat follows what someone actually pays for.
read -r -d '' MAPPER <<'JSON' || true
{
  "name": "crowe tier",
  "protocol": "openid-connect",
  "protocolMapper": "oidc-usermodel-attribute-mapper",
  "config": {
    "user.attribute": "crowe_tier",
    "claim.name": "tier",
    "jsonType.label": "String",
    "id.token.claim": "true",
    "access.token.claim": "true",
    "userinfo.token.claim": "true",
    "multivalued": "false"
  }
}
JSON

HAS_MAPPER="$(curl -fsS -H "Authorization: Bearer $TOKEN" \
  "$KC/admin/realms/$REALM/clients/$CID/protocol-mappers/models" \
  | python3 -c "import sys,json;print(any(m['name']=='crowe tier' for m in json.load(sys.stdin)))")"

if [ "$HAS_MAPPER" = "False" ]; then
  curl -fsS -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    "$KC/admin/realms/$REALM/clients/$CID/protocol-mappers/models" -d "$MAPPER" >/dev/null
  echo "added 'crowe tier' protocol mapper"
else
  echo "'crowe tier' mapper already present"
fi

# Confidential client secret. Written 0600, never echoed.
mkdir -p "$(dirname "$SECRET_OUT")"
umask 177
curl -fsS -H "Authorization: Bearer $TOKEN" \
  "$KC/admin/realms/$REALM/clients/$CID/client-secret" | jq_get '["value"]' > "$SECRET_OUT"
chmod 600 "$SECRET_OUT"
echo "client secret written to $SECRET_OUT (sha256 head: $(shasum -a 256 "$SECRET_OUT" | cut -c1-12))"

# Verify. Expect 302 or 200 (login page), NOT 400 unknown_client / invalid redirect.
echo -n "authorize probe (expect 302/200): "
curl -s -o /dev/null -w "%{http_code}\n" \
  "$KC/realms/$REALM/protocol/openid-connect/auth?client_id=$CLIENT_ID&response_type=code&scope=openid&redirect_uri=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1],safe=''))" "$REDIRECT_LEGACY")"
