<template>
  <div :class="a" v-if="b">{{ b }}</div>
</template>

<script setup lang="ts">
const a = "x";
const b = true;
</script>
