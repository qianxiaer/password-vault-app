<script setup lang="ts">
export type IconName =
  | "shield-lock"
  | "layers"
  | "star"
  | "star-filled"
  | "inbox"
  | "folder"
  | "shield-check"
  | "shield-alert"
  | "key-round"
  | "folder-open"
  | "download"
  | "upload"
  | "refresh-cw"
  | "lock"
  | "search"
  | "plus"
  | "x"
  | "eye"
  | "eye-off"
  | "copy"
  | "check"
  | "external-link"
  | "pencil"
  | "trash"
  | "settings"
  | "chevron-up"
  | "chevron-down"
  | "sun"
  | "moon"
  | "minus"
  | "square"
  | "copy-window"
  | "alert-triangle"
  | "info"
  | "sparkles"
  | "file-text"
  | "globe"
  | "user";

withDefaults(
  defineProps<{
    name: IconName;
    size?: number;
    strokeWidth?: number;
  }>(),
  {
    size: 16,
    strokeWidth: 1.75,
  }
);
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    :stroke-width="strokeWidth"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    class="pv-icon"
  >
    <template v-if="name === 'shield-lock'">
      <path d="M12 2.5 4.5 5.5v6.2c0 4.9 3.2 9.1 7.5 10.3 4.3-1.2 7.5-5.4 7.5-10.3V5.5L12 2.5z" />
      <rect x="9.2" y="10.8" width="5.6" height="4.4" rx="1.1" />
      <path d="M10.4 10.8V9.4a1.6 1.6 0 0 1 3.2 0v1.4" />
    </template>

    <template v-else-if="name === 'layers'">
      <path d="m12 3 9 4.5-9 4.5-9-4.5L12 3z" />
      <path d="m3 12 9 4.5 9-4.5" />
      <path d="m3 16.5 9 4.5 9-4.5" />
    </template>

    <template v-else-if="name === 'star'">
      <path d="m12 3.2 2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.1 6.6 20l1-6.1-4.4-4.3 6.1-.9L12 3.2z" />
    </template>

    <template v-else-if="name === 'star-filled'">
      <path
        fill="currentColor"
        d="m12 3.2 2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.1 6.6 20l1-6.1-4.4-4.3 6.1-.9L12 3.2z"
      />
    </template>

    <template v-else-if="name === 'inbox'">
      <path d="M4 13V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v7" />
      <path d="M3.5 13h5l1.5 2.5h4l1.5-2.5h5v5a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2v-5z" />
    </template>

    <template v-else-if="name === 'folder'">
      <path d="M3 6.5A2.5 2.5 0 0 1 5.5 4H9l2 2.5h7.5A2.5 2.5 0 0 1 21 9v8.5a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 17.5v-11z" />
    </template>

    <template v-else-if="name === 'shield-check'">
      <path d="M12 2.5 4.5 5.5v6.2c0 4.9 3.2 9.1 7.5 10.3 4.3-1.2 7.5-5.4 7.5-10.3V5.5L12 2.5z" />
      <path d="m9 12.2 2.1 2.1 4-4.2" />
    </template>

    <template v-else-if="name === 'shield-alert'">
      <path d="M12 2.5 4.5 5.5v6.2c0 4.9 3.2 9.1 7.5 10.3 4.3-1.2 7.5-5.4 7.5-10.3V5.5L12 2.5z" />
      <path d="M12 8.5v4.5" />
      <circle cx="12" cy="16" r="0.6" fill="currentColor" />
    </template>

    <template v-else-if="name === 'key-round'">
      <circle cx="8" cy="15" r="4" />
      <path d="m10.85 12.15 7.65-7.65" />
      <path d="m16 7 2 2" />
      <path d="m18.5 4.5 2 2" />
    </template>

    <template v-else-if="name === 'folder-open'">
      <path d="M3 7a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v1" />
      <path d="M3 10.5h15.5a1.5 1.5 0 0 1 1.45 1.88l-1.35 5.24A2 2 0 0 1 16.66 19H5a2 2 0 0 1-2-2v-6.5z" />
    </template>

    <template v-else-if="name === 'download'">
      <path d="M12 3.5v11.5" />
      <path d="m7.5 10.5 4.5 4.5 4.5-4.5" />
      <path d="M4 17.5v1.5a1.5 1.5 0 0 0 1.5 1.5h13a1.5 1.5 0 0 0 1.5-1.5v-1.5" />
    </template>

    <template v-else-if="name === 'upload'">
      <path d="M12 15V3.5" />
      <path d="m7.5 8 4.5-4.5L16.5 8" />
      <path d="M4 17.5v1.5a1.5 1.5 0 0 0 1.5 1.5h13a1.5 1.5 0 0 0 1.5-1.5v-1.5" />
    </template>

    <template v-else-if="name === 'refresh-cw'">
      <path d="M20 4v5h-5" />
      <path d="M4 20v-5h5" />
      <path d="M18.6 9A7.5 7.5 0 0 0 5.6 6.8L4 9" />
      <path d="M5.4 15a7.5 7.5 0 0 0 13 2.2L20 15" />
    </template>

    <template v-else-if="name === 'lock'">
      <rect x="4.5" y="10.5" width="15" height="10" rx="2" />
      <path d="M8 10.5V7.5a4 4 0 0 1 8 0v3" />
    </template>

    <template v-else-if="name === 'search'">
      <circle cx="11" cy="11" r="6.5" />
      <path d="m16 16 4.2 4.2" />
    </template>

    <template v-else-if="name === 'plus'">
      <path d="M12 5v14" />
      <path d="M5 12h14" />
    </template>

    <template v-else-if="name === 'x'">
      <path d="M18 6 6 18" />
      <path d="m6 6 12 12" />
    </template>

    <template v-else-if="name === 'eye'">
      <path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z" />
      <circle cx="12" cy="12" r="2.8" />
    </template>

    <template v-else-if="name === 'eye-off'">
      <path d="M3 3l18 18" />
      <path d="M10.6 10.6a2.5 2.5 0 0 0 3.4 3.4" />
      <path d="M9.4 5.7A9.4 9.4 0 0 1 12 5.5c5.5 0 9.5 6.5 9.5 6.5a16.8 16.8 0 0 1-3.3 4" />
      <path d="M6.4 6.6A16.5 16.5 0 0 0 2.5 12S6.5 18.5 12 18.5c1.5 0 2.9-.3 4.2-.9" />
    </template>

    <template v-else-if="name === 'copy'">
      <rect x="9" y="9" width="11" height="11" rx="2" />
      <path d="M5 15H4.5A1.5 1.5 0 0 1 3 13.5v-9A1.5 1.5 0 0 1 4.5 3h9A1.5 1.5 0 0 1 15 4.5V5" />
    </template>

    <template v-else-if="name === 'check'">
      <path d="m5 12.5 4.5 4.5L19 7" />
    </template>

    <template v-else-if="name === 'external-link'">
      <path d="M14 4h6v6" />
      <path d="M10 14 20 4" />
      <path d="M19 13.5v5A1.5 1.5 0 0 1 17.5 20h-12A1.5 1.5 0 0 1 4 18.5v-12A1.5 1.5 0 0 1 5.5 5h5" />
    </template>

    <template v-else-if="name === 'pencil'">
      <path d="M14.5 4.5 19.5 9.5" />
      <path d="m4 20 4.5-1 11-11a2.1 2.1 0 0 0-3-3l-11 11L4 20z" />
    </template>

    <template v-else-if="name === 'trash'">
      <path d="M4 6h16" />
      <path d="M9.5 6V4h5v2" />
      <path d="M6.5 6v13a1.5 1.5 0 0 0 1.5 1.5h8a1.5 1.5 0 0 0 1.5-1.5V6" />
      <path d="M10 10.5v6" />
      <path d="M14 10.5v6" />
    </template>

    <template v-else-if="name === 'settings'">
      <circle cx="12" cy="12" r="3" />
      <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
    </template>

    <template v-else-if="name === 'chevron-up'">
      <path d="m6 15 6-6 6 6" />
    </template>

    <template v-else-if="name === 'chevron-down'">
      <path d="m6 9 6 6 6-6" />
    </template>

    <template v-else-if="name === 'sun'">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2.5v2" />
      <path d="M12 19.5v2" />
      <path d="m5.3 5.3 1.4 1.4" />
      <path d="m17.3 17.3 1.4 1.4" />
      <path d="M2.5 12h2" />
      <path d="M19.5 12h2" />
      <path d="m5.3 18.7 1.4-1.4" />
      <path d="m17.3 6.7 1.4-1.4" />
    </template>

    <template v-else-if="name === 'moon'">
      <path d="M20 14.5A8 8 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5z" />
    </template>

    <template v-else-if="name === 'minus'">
      <path d="M5 12h14" />
    </template>

    <template v-else-if="name === 'square'">
      <rect x="5" y="5" width="14" height="14" rx="1.5" />
    </template>

    <template v-else-if="name === 'copy-window'">
      <rect x="4" y="8" width="12" height="12" rx="1.5" />
      <path d="M8 8V5.5A1.5 1.5 0 0 1 9.5 4h9A1.5 1.5 0 0 1 20 5.5v9a1.5 1.5 0 0 1-1.5 1.5H16" />
    </template>

    <template v-else-if="name === 'alert-triangle'">
      <path d="M10.3 4.2 2.8 17.5A1.8 1.8 0 0 0 4.4 20h15.2a1.8 1.8 0 0 0 1.6-2.5L13.7 4.2a1.9 1.9 0 0 0-3.4 0z" />
      <path d="M12 9.5v4.5" />
      <circle cx="12" cy="16.8" r="0.6" fill="currentColor" />
    </template>

    <template v-else-if="name === 'info'">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 11.5v5" />
      <circle cx="12" cy="8.2" r="0.6" fill="currentColor" />
    </template>

    <template v-else-if="name === 'sparkles'">
      <path d="m12 3 1.7 4.8L18.5 9.5l-4.8 1.7L12 16l-1.7-4.8L5.5 9.5l4.8-1.7L12 3z" />
      <path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15z" />
    </template>

    <template v-else-if="name === 'file-text'">
      <path d="M14 3H6.5A2 2 0 0 0 4.5 5v14a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2V8.5L14 3z" />
      <path d="M14 3v5.5h5.5" />
      <path d="M8.5 13h7" />
      <path d="M8.5 16.5h5" />
    </template>

    <template v-else-if="name === 'globe'">
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18" />
      <path d="M12 3a13.5 13.5 0 0 1 0 18 13.5 13.5 0 0 1 0-18z" />
    </template>

    <template v-else-if="name === 'user'">
      <circle cx="12" cy="8.5" r="3.5" />
      <path d="M5 19.5a7 7 0 0 1 14 0" />
    </template>
  </svg>
</template>

<style scoped>
.pv-icon {
  flex: none;
  display: inline-block;
  vertical-align: middle;
}
</style>
