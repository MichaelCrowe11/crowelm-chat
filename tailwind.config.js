import typography from "@tailwindcss/typography";
import containerQueries from "@tailwindcss/container-queries";

// Crowe Logic gold ramp — reused for every accent family so blue/sky/indigo/
// emerald all render gold without touching components.
const gold = {
	50: "#faf6ea", 100: "#f1e8cf", 200: "#e6d3a3", 300: "#d8bd76", 400: "#d4bb82",
	500: "#bfa669", 600: "#a68d54", 700: "#837042", 800: "#5f5230", 900: "#3d351f", 950: "#221d11"
};

/** @type {import("tailwindcss").Config} */
export default {
	darkMode: "class",
	content: ["./src/**/*.{html,js,svelte,ts}"],
	theme: {
		extend: {
			colors: {
				gray: {
					50: "#f3f0e6", 100: "#e8e2cf", 200: "#d8d1bd", 300: "#b6b2a6", 400: "#8f8c84",
					500: "#6b6962", 600: "#3a3a3c", 700: "#1c1c1f", 800: "#141416", 850: "#101012",
					900: "#0b0b0c", 950: "#070708"
				},
				crowe: { ink: "#0b0b0c", panel: "#101012", gold: "#bfa669", goldBright: "#d4bb82", cream: "#e8e2cf", muted: "#b6b2a6" },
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
