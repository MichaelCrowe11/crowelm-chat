import typography from "@tailwindcss/typography";
import containerQueries from "@tailwindcss/container-queries";

// Crowe Logic gold ramp, reused for every accent family so blue/sky/indigo/
// emerald all render gold without touching components.
//
// Anchored to the Crowe Logic Desktop tokens (crowe-logic-desktop/renderer/
// styles.css) so the chat and the desktop app are the same brand rather than
// two golds that nearly match. 500 is the paper gold (--gold, the step that
// clears contrast on a light surface) and 400 is the graphite gold (the dark
// theme's --gold, which has to be lighter to hold against a near-black page).
// 700 is --gold-deep, the text-safe step on paper.
const gold = {
	50: "#faf4e8", 100: "#f2e6cd", 200: "#e7d2a2", 300: "#dcbd79", 400: "#d2ad62",
	500: "#b8893a", 600: "#a2782f", 700: "#8c682c", 800: "#6a4f22", 900: "#453417", 950: "#261c0c"
};

/** @type {import("tailwindcss").Config} */
export default {
	darkMode: "class",
	content: ["./src/**/*.{html,js,svelte,ts}"],
	theme: {
		extend: {
			colors: {
				// Neutral, a hair cool, rather than the warm parchment this ladder
				// used to carry. The desktop arrived at neutral the hard way: with
				// warm neutrals under a warm accent there is nothing left for the
				// gold to be warm against, and the whole screen browns. Greys are
				// grey; the gold is the only warm thing on screen.
				// 50/100 are the paper steps, 700/800/900 the graphite ones.
				gray: {
					50: "#f6f6f8", 100: "#eeeef1", 200: "#e0e0e5", 300: "#c6c6ce", 400: "#9a9aa2",
					500: "#63636c", 600: "#3d3d44", 700: "#1c1c1f", 800: "#141416", 850: "#0f0f11",
					900: "#0a0a0b", 950: "#060607"
				},
				crowe: { ink: "#0a0a0b", panel: "#141416", raised: "#1c1c1f", gold: "#b8893a", goldBright: "#d2ad62", cream: "#f6f6f8", muted: "#9a9aa2" },
				sky: gold, blue: gold, indigo: gold, emerald: gold, primary: gold
			},
			typography: {
				DEFAULT: { css: { pre: false, code: false, "pre code": false, "code::before": false, "code::after": false } }
			},
			padding: { "safe-bottom": "env(safe-area-inset-bottom)" },
			transitionProperty: { width: "width" }
		}
	},
	plugins: [typography, containerQueries]
};
