<script setup>
import { computed } from "vue";
import { LoaderCircle } from "@lucide/vue";

const props = defineProps({
  variant: { type: String, default: "primary" }, // primary | secondary | danger | ghost | ghost-danger
  size: { type: String, default: "md" }, // sm | md | lg
  icon: { type: [Object, Function], default: null },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  type: { type: String, default: "button" },
});

const VARIANTS = {
  primary: "bg-indigo-600 text-white hover:bg-indigo-700 focus-visible:ring-indigo-500 shadow-sm",
  secondary: "bg-white text-slate-700 border border-slate-300 hover:bg-slate-50 focus-visible:ring-slate-400",
  danger: "bg-white text-red-600 border border-red-200 hover:bg-red-50 focus-visible:ring-red-500",
  ghost: "text-slate-600 hover:bg-slate-100 hover:text-slate-900 focus-visible:ring-slate-400",
  "ghost-danger": "text-red-600 hover:bg-red-50 hover:text-red-700 focus-visible:ring-red-500",
};
const SIZES = {
  sm: "h-8 px-2.5 text-sm gap-1.5",
  md: "h-10 px-4 text-sm gap-2",
  lg: "h-11 px-5 text-base gap-2",
};
const ICON_SIZES = { sm: 16, md: 18, lg: 20 };

const classes = computed(() => [
  "inline-flex items-center justify-center whitespace-nowrap rounded-lg font-medium transition-colors",
  "focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2",
  "disabled:opacity-50 disabled:cursor-not-allowed",
  VARIANTS[props.variant] ?? VARIANTS.primary,
  SIZES[props.size] ?? SIZES.md,
]);
</script>

<template>
  <button :type="type" :class="classes" :disabled="disabled || loading" :aria-busy="loading">
    <LoaderCircle v-if="loading" :size="ICON_SIZES[size]" class="animate-spin shrink-0" aria-hidden="true" />
    <component :is="icon" v-else-if="icon" :size="ICON_SIZES[size]" class="shrink-0" aria-hidden="true" />
    <slot />
  </button>
</template>
