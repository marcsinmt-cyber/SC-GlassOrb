<script lang="ts">
  // A QR code from the hub: dark on white with the quiet zone the standard asks for, in every
  // theme, because cameras read light codes on dark ground badly.
  let { path, size, label }: { path: string; size: number; label: string } = $props();
</script>

<svg role="img" aria-label={label} viewBox="-4 -4 {size + 8} {size + 8}" shape-rendering="crispEdges">
  <rect x="-4" y="-4" width={size + 8} height={size + 8} fill="#fff" />
  <path d={path} fill="#000" />
</svg>

<style>
  svg {
    display: block;
    width: 100%;
    height: auto;
  }
</style>
