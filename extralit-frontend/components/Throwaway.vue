<template>
  <div v-if="b" :class="a">{{ b }}</div>
</template>

<script setup lang="ts">
const a = "x";
const b = true;
</script>
