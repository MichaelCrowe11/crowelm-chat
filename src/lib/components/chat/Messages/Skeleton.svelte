<script lang="ts">
	export let size = 'md';
</script>

<!-- The waiting state before the first token. Upstream draws a pulsing dot;
     this draws the Crowe rotor turning, so the same mark that identifies the
     assistant is also what shows it working. Sizes are a step up from the dot
     they replace, because a mark needs enough room to read as a shape.
     Styling lives in /static/custom.css so the theme owns the motion. -->
<span
	class="clm-whirl inline-block {size === 'md'
		? 'size-5 my-1'
		: size === 'xs'
			? 'size-3 my-0.5'
			: 'size-4 my-0.5'} mx-1"
	role="status"
	aria-label="Thinking"
></span>
