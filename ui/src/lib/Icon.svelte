<script lang="ts">
  import { ICONS, type IconName } from './icons';

  let { name, size = 32 }: { name: IconName; size?: number } = $props();
</script>

<svg
  aria-hidden="true"
  viewBox="0 0 24 24"
  width={size}
  height={size}
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  {@html ICONS[name]}
</svg>

<style>
  svg {
    flex: none;
  }
</style>
