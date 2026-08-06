"""Public marketing pages served as real HTML, outside the SvelteKit SPA.

WHY THESE ARE NOT SVELTEKIT ROUTES
----------------------------------
`src/routes/+layout.js` sets `export const ssr = false`, so the frontend cannot
prerender: any route added there is client-rendered only, with no crawlable
HTML and no per-page Open Graph card. Worse, the root layout cannot be escaped
in SvelteKit and it redirects tokenless visitors to `/auth?redirect=...`, so a
public /download placed inside the SPA would bounce anonymous visitors to a
sign-in screen. A download page that demands a login is not a download page.

So these render server side, from this router, which `main.py` mounts BEFORE the
SPA catch-all. They link `/static/custom.css` rather than restating any colour,
which means they inherit the exact Crowe Logic ladder (and both themes, and the
self-hosted faces) from the same file the chat app uses. A token change upstream
propagates here for free; a copied hex value would silently fork the brand.

No new dependencies: this app has no Jinja2, so the markup is composed here.
"""

from __future__ import annotations

import html

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()

SITE = 'https://crowelm.com'
OG_IMAGE = '/static/brand/og-card.png'

# ---------------------------------------------------------------------------
# Download builds.
#
# Every value here is verified against the bucket, not copied from notes: both
# URLs return 200, the byte lengths match, and both sha256 values were confirmed
# by streaming the actual artifact and hashing it. Do not edit a sha by hand. If
# a build is republished, re-hash it:
#   curl -sS <url> | shasum -a 256
# ---------------------------------------------------------------------------
CORTEX_VERSION = '0.16.3'
DOWNLOADS_BASE = 'https://storage.googleapis.com/deepparallel-site-crowe/downloads'

BUILDS = [
    {
        'label': 'macOS, Apple silicon',
        'note': 'M1 and later',
        'file': f'CroweLogicCortex-{CORTEX_VERSION}-arm64.dmg',
        'size': '135 MB',
        'sha256': '3bca25bf59667dfcd0b893bb5332713991e2c6cd1d4ad2fdb79032bdced2c22a',
    },
    {
        'label': 'macOS, Intel',
        'note': 'x86_64',
        'file': f'CroweLogicCortex-{CORTEX_VERSION}-x64.dmg',
        'size': '140 MB',
        'sha256': '98dd50d8b18b432a1f17bccc58d2f6dddf0302ce4677355600e85177c430e930',
    },
]

# ---------------------------------------------------------------------------
# Plans.
#
# SOURCE OF TRUTH: the control plane's /api/public/plans, which is what the
# billing system actually charges against once STRIPE_PRICE_* env vars point at
# the matching Stripe prices. These numbers MUST equal the advertised prices
# there. They are restated here rather than fetched at render time because that
# endpoint lives in a different service (api.crowelogic.com) and a marketing
# page must not fail to paint because another service is slow.
#
# If you change a price, change it in three places or it will silently disagree:
#   1. the control plane plans row (what /api/public/plans advertises)
#   2. the Stripe price behind STRIPE_PRICE_<PLAN>[_ANNUAL]
#   3. here
#
# `self_serve` is False where checkout genuinely cannot complete yet. Team is
# priced per seat with a 3 seat minimum, and create_self_checkout does not pass a
# quantity, so Team cannot be bought without overcharging or undercharging. It
# stays contact-sales until seat quantity is wired.
# ---------------------------------------------------------------------------
PLANS = [
    {
        'id': 'personal',
        'name': 'Personal',
        'price': '$29',
        'cadence': 'per month',
        'annual': '$300 billed yearly',
        'for': 'One operator, one machine.',
        'self_serve': True,
        'benefits': [
            ('750 credits a month', 'Enough for steady daily work without metering anxiety.'),
            ('Router across model tiers', 'The cheap model answers cheap questions, so your credits last.'),
            ('One hour of session memory', 'Pick up a thread without re-explaining the project.'),
            ('Bring your own keys', 'Point it at your own provider accounts when you would rather pay them directly.'),
        ],
    },
    {
        'id': 'pro',
        'name': 'Pro',
        'price': '$149',
        'cadence': 'per month',
        'annual': '$1,524 billed yearly',
        'for': 'The operator who lives in the terminal all day.',
        'featured': True,
        'self_serve': True,
        'benefits': [
            ('3,000 credits a month', 'Four times Personal, for work that runs all day instead of in bursts.'),
            ('Flagship model routing', 'The expensive models are in the lane, not behind an upgrade prompt.'),
            ('Hosted remote IDE pool', 'A real environment on demand, so a broken laptop is not a lost day.'),
            ('Priority routing', 'Your turns go first when the queue is deep.'),
        ],
    },
    {
        'id': 'max',
        'name': 'Max',
        'price': '$199',
        'cadence': 'per month',
        'annual': '$2,028 billed yearly',
        'for': 'Long autonomous runs that would exhaust a normal plan.',
        'self_serve': True,
        'benefits': [
            ('50 million standard tokens a month', 'Two buckets, so ordinary work never eats the flagship budget.'),
            ('10 million flagship tokens a month', 'A separate, protected allowance for the heaviest models.'),
            ('Priority queue', 'First in line at peak, when it matters most.'),
            ('Cluster scale ceilings', 'Room for jobs that run for hours rather than minutes.'),
        ],
    },
]

CONTACT_PLANS = [
    {
        'name': 'Team',
        'price': '$49',
        'cadence': 'per seat, per month',
        'for': 'Three to twenty five seats, sharing one credit pool.',
        'why': 'Seat billing is not self-serve yet, so we set it up with you rather than guess your seat count.',
    },
    {
        'name': 'Enterprise',
        'price': 'Let us talk',
        'cadence': '',
        'for': 'Twenty five seats and up, with SSO and cost reporting.',
        'why': 'Priced against your actual workload instead of a tier that will not fit it.',
    },
]

# Theme bootstrap. Runs before first paint so the page does not flash the wrong
# scheme. Reads the SAME localStorage key the chat app writes, so a visitor who
# picked dark in the app gets dark here, on the same origin, with no server
# round trip. Falls back to the OS preference.
THEME_BOOTSTRAP = """
(function () {
  try {
    var t = localStorage.getItem('theme') || '';
    var dark = t.indexOf('dark') !== -1
      || (t.indexOf('light') === -1
          && window.matchMedia('(prefers-color-scheme: dark)').matches);
    if (dark) document.documentElement.classList.add('dark');
  } catch (e) {
    if (window.matchMedia('(prefers-color-scheme: dark)').matches)
      document.documentElement.classList.add('dark');
  }
})();
"""

PAGE_CSS = """
*, *::before, *::after { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--clm-cream);
  color: var(--clm-ink);
  font-family: var(--clm-body);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}
a { color: inherit; }
.wrap { max-width: 62rem; margin: 0 auto; padding: 0 1.5rem; }
header.bar {
  border-bottom: 1px solid var(--clm-line);
  padding: 1.15rem 0;
  position: sticky; top: 0;
  background: color-mix(in srgb, var(--clm-cream) 92%, transparent);
  backdrop-filter: blur(8px);
  z-index: 10;
}
header.bar .wrap { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.brand { display: inline-flex; align-items: center; gap: .6rem; text-decoration: none; }
.brand img { height: 26px; width: auto; display: block; }
nav.links { display: flex; gap: 1.4rem; font-size: .82rem; letter-spacing: .01em; }
nav.links a { text-decoration: none; color: var(--clm-muted); }
nav.links a:hover { color: var(--clm-gold-text); }

.eyebrow {
  display: inline-flex; align-items: center; gap: .5rem;
  font-family: var(--clm-mono);
  font-size: .68rem; text-transform: uppercase; letter-spacing: .22em;
  color: var(--clm-gold-text);
  border: 1px solid color-mix(in srgb, var(--clm-gold) 30%, transparent);
  border-radius: 999px;
  padding: .3rem .7rem .3rem .55rem;
}
.eyebrow::before {
  content: ""; width: .38rem; height: .38rem; border-radius: 999px;
  background: var(--clm-gold); display: inline-block;
}
h1 {
  font-family: var(--clm-display);
  font-weight: 600;
  font-size: clamp(2rem, 5vw, 3.1rem);
  line-height: 1.08;
  letter-spacing: -.015em;
  margin: 1.1rem 0 0;
}
.sub { font-size: clamp(1rem, 2vw, 1.18rem); color: var(--clm-muted); margin: .9rem 0 0; max-width: 46rem; }
h2 {
  font-family: var(--clm-display);
  font-weight: 600;
  font-size: clamp(1.35rem, 3vw, 1.9rem);
  letter-spacing: -.01em;
  margin: 0 0 .4rem;
}
section { padding: 3.2rem 0; border-top: 1px solid var(--clm-line); }
section.hero { padding-top: 3.6rem; border-top: 0; }
.lede { color: var(--clm-muted); max-width: 46rem; margin: 0 0 1.6rem; }

.card {
  background: var(--clm-raised);
  border: 1px solid var(--clm-line);
  border-radius: .125rem;
  box-shadow: var(--clm-z1);
  padding: 1.35rem;
}
.grid { display: grid; gap: 1rem; }
@media (min-width: 46rem) { .grid.two { grid-template-columns: 1fr 1fr; } }
@media (min-width: 60rem) { .grid.three { grid-template-columns: repeat(3, 1fr); } }

.btn {
  display: inline-flex; align-items: center; gap: .5rem;
  background: var(--clm-gold); color: var(--clm-on-gold);
  font-weight: 600; font-size: .92rem;
  text-decoration: none;
  padding: .7rem 1.1rem;
  border-radius: .125rem;
  border: 1px solid color-mix(in srgb, var(--clm-gold) 70%, black);
  transition: transform .16s var(--clm-ease), box-shadow .16s var(--clm-ease);
}
.btn:hover { box-shadow: var(--clm-z2); transform: translateY(-1px); }
.btn.ghost {
  background: transparent; color: var(--clm-gold-text);
  border-color: color-mix(in srgb, var(--clm-gold) 35%, transparent);
}
.meta { font-family: var(--clm-mono); font-size: .72rem; color: var(--clm-muted); }
.sha {
  font-family: var(--clm-mono); font-size: .66rem;
  color: var(--clm-muted); word-break: break-all;
  background: var(--clm-code-bg);
  padding: .45rem .55rem; border-radius: .125rem;
  margin-top: .7rem;
}
.plan { display: flex; flex-direction: column; }
.plan.featured { border-color: color-mix(in srgb, var(--clm-gold) 45%, transparent); box-shadow: var(--clm-z2); }
.price { font-family: var(--clm-display); font-size: 2.3rem; font-weight: 600; line-height: 1; }
.cadence { color: var(--clm-muted); font-size: .82rem; }
.benefits { list-style: none; padding: 0; margin: 1.1rem 0 1.4rem; }
.benefits li { padding: .5rem 0; border-top: 1px solid var(--clm-line); font-size: .89rem; }
.benefits li:first-child { border-top: 0; }
.benefits b { display: block; font-weight: 600; }
.benefits span { color: var(--clm-muted); }
.plan .spacer { flex: 1; }
.steps { counter-reset: s; list-style: none; padding: 0; margin: 0; }
.steps li { counter-increment: s; position: relative; padding: .55rem 0 .55rem 2.1rem; font-size: .92rem; }
.steps li::before {
  content: counter(s);
  position: absolute; left: 0; top: .55rem;
  width: 1.4rem; height: 1.4rem; border-radius: 999px;
  display: grid; place-items: center;
  font-family: var(--clm-mono); font-size: .7rem;
  color: var(--clm-gold-text);
  border: 1px solid color-mix(in srgb, var(--clm-gold) 30%, transparent);
}
code {
  font-family: var(--clm-mono); font-size: .84rem;
  background: var(--clm-code-bg); padding: .1rem .35rem; border-radius: .125rem;
}
pre {
  font-family: var(--clm-mono); font-size: .8rem;
  background: var(--clm-code-bg); padding: .8rem .9rem;
  border-radius: .125rem; overflow-x: auto; margin: .6rem 0 0;
}
.ps { border-left: 2px solid color-mix(in srgb, var(--clm-gold) 45%, transparent); padding-left: 1rem; }
footer { border-top: 1px solid var(--clm-line); padding: 2.2rem 0 3rem; color: var(--clm-muted); font-size: .82rem; }
footer a { color: var(--clm-gold-text); text-decoration: none; }
"""


def _shell(*, title: str, description: str, path: str, body: str) -> str:
    """Wrap page body in the shared document, inheriting the brand stylesheet."""
    t = html.escape(title)
    d = html.escape(description)
    url = f'{SITE}{path}'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Crowe Logic">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{OG_IMAGE}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{SITE}{OG_IMAGE}">
<link rel="icon" href="/static/favicon.svg">
<script>{THEME_BOOTSTRAP}</script>
<link rel="stylesheet" href="/static/custom.css">
<style>{PAGE_CSS}</style>
</head>
<body>
<header class="bar"><div class="wrap">
  <a class="brand" href="/" aria-label="Crowe Logic">
    <img src="/static/brand/wordmark.svg" alt="Crowe Logic">
  </a>
  <nav class="links">
    <a href="/download">Download</a>
    <a href="/pricing">Pricing</a>
    <a href="/">Open the app</a>
  </nav>
</div></header>
{body}
<footer><div class="wrap">
  Crowe Logic, Inc. Built on a working commercial operation, not a demo.
  <br>
  <a href="/download">Download</a> &middot; <a href="/pricing">Pricing</a> &middot;
  <a href="/">CroweLM Chat</a>
</div></footer>
</body>
</html>"""


@router.get('/download', response_class=HTMLResponse, include_in_schema=False)
async def download_page() -> HTMLResponse:
    cards = []
    for b in BUILDS:
        href = f'{DOWNLOADS_BASE}/{b["file"]}'
        cards.append(f"""
      <article class="card">
        <h2 style="font-size:1.1rem;margin-bottom:.1rem">{html.escape(b['label'])}</h2>
        <p class="meta">{html.escape(b['note'])} &middot; {html.escape(b['size'])}</p>
        <p style="margin:.9rem 0 0"><a class="btn" href="{href}">Download the .dmg</a></p>
        <p class="meta" style="margin:.8rem 0 0">Verify before you open it:</p>
        <div class="sha">shasum -a 256 {html.escape(b['file'])}<br>{b['sha256']}</div>
      </article>""")

    body = f"""
<section class="hero"><div class="wrap">
  <span class="eyebrow">Crowe Logic Cortex v{CORTEX_VERSION}</span>
  <h1>Your terminal, your models, your machine.</h1>
  <p class="sub">
    Crowe Logic Cortex is a desktop workspace that runs agent pipelines end to end:
    chat proposes a pipeline, every step streams a real result, and each step's
    output flows into the next. Signed and notarized by Apple, so it opens clean
    with no security overrides.
  </p>
  <p style="margin-top:1.5rem">
    <a class="btn" href="#builds">Get the build</a>
    <a class="btn ghost" href="/pricing" style="margin-left:.5rem">See what it costs</a>
  </p>
</div></section>

<section id="builds"><div class="wrap">
  <h2>Pick your Mac</h2>
  <p class="lede">
    Both builds are the same release. If you bought your Mac in 2021 or later, you
    want Apple silicon.
  </p>
  <div class="grid two">{''.join(cards)}</div>
  <p class="meta" style="margin-top:1.2rem">
    Windows and Linux are not published yet. The published checksums above are the
    ones we verify against the bucket, so you can confirm your copy is ours.
  </p>
</div></section>

<section><div class="wrap">
  <h2>Installing it</h2>
  <ol class="steps" style="max-width:44rem">
    <li>Download the build that matches your Mac, above.</li>
    <li>Open the .dmg and drag Crowe Logic Cortex to your Applications folder.</li>
    <li>Launch it. It is notarized, so no right-click-to-open dance and no
        Gatekeeper override.</li>
    <li>Sign in with your Crowe ID. Do not have one? The app creates it on first run.</li>
  </ol>
  <p class="meta" style="margin-top:1rem">
    Paranoid, in the good way? Run the <code>shasum</code> line on each card and
    compare it to the checksum printed there before you open anything.
  </p>
</div></section>

<section><div class="wrap">
  <h2>What it costs</h2>
  <p class="lede">
    The app is the front end. The plan behind it decides how much model capacity
    you get. Personal runs $29 a month, and there is a free tier to try it first.
  </p>
  <a class="btn" href="/pricing">Compare the plans</a>
</div></section>
"""
    return HTMLResponse(
        _shell(
            title=f'Download Crowe Logic Cortex v{CORTEX_VERSION}',
            description=(
                'Signed and notarized macOS builds of Crowe Logic Cortex, the desktop '
                'workspace that runs agent pipelines end to end. Published checksums included.'
            ),
            path='/download',
            body=body,
        )
    )


@router.get('/pricing', response_class=HTMLResponse, include_in_schema=False)
async def pricing_page() -> HTMLResponse:
    plan_cards = []
    for p in PLANS:
        rows = ''.join(f'<li><b>{html.escape(f)}</b><span>{html.escape(b)}</span></li>' for f, b in p['benefits'])
        featured = ' featured' if p.get('featured') else ''
        tag = '<span class="eyebrow" style="margin-bottom:.9rem">Most chosen</span><br>' if p.get('featured') else ''
        plan_cards.append(f"""
      <article class="card plan{featured}">
        {tag}
        <h2 style="font-size:1.15rem;margin-bottom:.15rem">{html.escape(p['name'])}</h2>
        <p class="meta" style="margin:0 0 .9rem">{html.escape(p['for'])}</p>
        <div class="price">{html.escape(p['price'])}</div>
        <div class="cadence">{html.escape(p['cadence'])}, or {html.escape(p['annual'])}</div>
        <ul class="benefits">{rows}</ul>
        <div class="spacer"></div>
        <a class="btn" href="#how-to-start">Start {html.escape(p['name'])}</a>
      </article>""")

    contact_cards = []
    for c in CONTACT_PLANS:
        cadence = f', {html.escape(c["cadence"])}' if c['cadence'] else ''
        contact_cards.append(f"""
      <article class="card">
        <h2 style="font-size:1.05rem;margin-bottom:.15rem">{html.escape(c['name'])}</h2>
        <p class="meta" style="margin:0 0 .8rem">{html.escape(c['for'])}</p>
        <div class="price" style="font-size:1.6rem">{html.escape(c['price'])}</div>
        <div class="cadence">{cadence.lstrip(', ')}</div>
        <p style="font-size:.86rem;color:var(--clm-muted);margin:.9rem 0 1.2rem">
          {html.escape(c['why'])}
        </p>
        <a class="btn ghost" href="mailto:michael@crowelogic.com?subject={html.escape(c['name'])}%20plan">
          Talk to us
        </a>
      </article>""")

    body = f"""
<section class="hero"><div class="wrap">
  <span class="eyebrow">Plans</span>
  <h1>Stop paying five vendors to do one job.</h1>
  <p class="sub">
    One subscription covers the router, the terminal agent, the desktop workspace,
    and the hosted environments. You pay for capacity, not per seat per tool, and
    you can point it at your own provider keys whenever you would rather pay them
    directly.
  </p>
</div></section>

<section><div class="wrap">
  <h2>The honest version of how metering works</h2>
  <p class="lede">
    Most tools either meter you invisibly and surprise you at the end of the month,
    or throttle you into a worse model without saying so. Crowe Logic splits your
    allowance into two buckets: ordinary work draws from a large standard budget,
    and the expensive flagship models draw from their own protected one. Routine
    turns can never quietly drain the budget you were saving for the hard problem,
    and you can read both counters at any time.
  </p>
</div></section>

<section><div class="wrap">
  <h2>Self-serve plans</h2>
  <p class="lede">Every plan below can be started today, by you, without talking to anyone.</p>
  <div class="grid three">{''.join(plan_cards)}</div>
</div></section>

<section><div class="wrap">
  <h2>Plans we set up with you</h2>
  <p class="lede">
    These are not self-serve, and we would rather say so than sell you a checkout
    that bills the wrong amount.
  </p>
  <div class="grid two">{''.join(contact_cards)}</div>
</div></section>

<section id="how-to-start"><div class="wrap">
  <h2>How to start, in forensic detail</h2>
  <p class="lede">
    Billing is tied to your Crowe ID, not to a browser session, so the purchase
    happens where your identity already lives. Four steps, about two minutes.
  </p>
  <ol class="steps" style="max-width:44rem">
    <li><a href="/download">Download Crowe Logic Cortex</a>, or install the CLI if
        you would rather stay in a terminal.</li>
    <li>Sign in with your Crowe ID. First run creates one if you do not have it.</li>
    <li>Pick your plan:
        <pre>crowe-logic upgrade personal
crowe-logic upgrade pro
crowe-logic upgrade max</pre>
        Add <code>--annual</code> for the yearly rate.</li>
    <li>That opens a Stripe checkout page in your browser. Pay there, and your plan
        is live on your Crowe ID the moment the payment clears. No license key to
        paste anywhere.</li>
  </ol>
  <p class="meta" style="margin-top:1rem">
    Changing or cancelling later is <code>crowe-logic billing</code>, which opens
    the same portal. You are never emailing us to cancel.
  </p>
</div></section>

<section><div class="wrap">
  <h2>Try it before you pay</h2>
  <p class="lede">
    There is a free tier with a daily cap. It is not a time-limited trial that
    dies on day fourteen, so you can keep it as long as you like and upgrade the
    day the cap starts getting in your way.
  </p>
  <a class="btn" href="/">Open CroweLM Chat</a>
  <a class="btn ghost" href="/download" style="margin-left:.5rem">Get the desktop app</a>
</div></section>

<section><div class="wrap">
  <div class="ps" style="max-width:46rem">
    <h2 style="font-size:1.1rem">The short version</h2>
    <p style="margin:.3rem 0 0">
      One subscription, priced on capacity, replacing the stack of per-tool seats
      you are paying for now. Personal is $29 a month, Pro is $149 for all-day use,
      and Max is $199 when your jobs run for hours. Two-bucket metering means
      routine work cannot eat your flagship budget. Billing lives on your Crowe ID,
      so upgrading is one command and cancelling is the same command. There is a
      free tier with a daily cap, so the only real cost of waiting is the time you
      keep spending stitching four tools together by hand.
    </p>
  </div>
</div></section>
"""
    return HTMLResponse(
        _shell(
            title='Crowe Logic pricing',
            description=(
                'One subscription for the router, terminal agent, desktop workspace, and '
                'hosted environments. Personal $29, Pro $149, Max $199. Free tier available.'
            ),
            path='/pricing',
            body=body,
        )
    )
