<script lang="ts">
  // The app's own mark (a placeholder until an own app mark is designed).
  let { size = 32 }: { size?: number } = $props();
</script>

<svg aria-hidden="true" viewBox="0 0 32 32" width={size} height={size}>
  <polygon points="8,2 30,2 30,24 24,30 2,30 2,8" fill="none" stroke="var(--acc)" stroke-width="2.5" />
  <rect x="11" y="11" width="10" height="10" fill="var(--acc)" />
</svg>

<style>
  svg {
    flex: none;
  }
</style>
