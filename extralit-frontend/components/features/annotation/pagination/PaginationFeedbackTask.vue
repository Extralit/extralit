<template>
  <div v-if="records.hasRecordsToAnnotate" class="pagination">
    <PageSizeSelector
      v-if="isBulkMode"
      v-model="recordCriteria.page.client.many"
      :options="recordCriteria.page.options"
    />
    <span class="pagination__info">
      <span aria-label="Current Record">{{ currentPage }}</span>
      <span v-if="isBulkMode" class="pagination__info--bulk">
        -
        {{ currentPageEnd }}</span
      >
      <span aria-label="Total Records">of {{ records.total }}</span>
    </span>
    <Pagination :record-criteria="recordCriteria" :total="records.total" />
  </div>
</template>

<script>
import { usePaginationFeedbackTaskViewModel } from "./usePaginationFeedbackTaskViewModel";

export default {
  name: "PaginationFeedbackTask",
  props: {
    recordCriteria: {
      type: Object,
      required: true,
    },
  },
  setup() {
    return usePaginationFeedbackTaskViewModel();
  },
  computed: {
    isBulkMode() {
      return this.recordCriteria.committed.page.isBulkMode;
    },
    currentPage() {
      return this.recordCriteria.committed.page.client.page;
    },
    currentPageEnd() {
      return this.currentPage + this.currentPageItemsSize - 1 > this.records.total
        ? this.records.total
        : this.currentPage + this.currentPageItemsSize - 1;
    },
    currentPageItemsSize() {
      return this.recordCriteria.committed.page.client.many;
    },
  },
};
</script>

<style lang="scss" scoped>
.pagination {
  user-select: none;
  display: flex;
  gap: $base-space;
  justify-content: right;
  align-items: center;
  &__info {
    @include font-size(13px);
    gap: calc($base-space / 2);
    display: flex;
    align-items: center;
    flex-direction: row;
    color: var(--fg-tertiary);

    &--bulk {
      align-items: center;
      display: flex;
      gap: calc($base-space / 2);
    }
  }
}
</style>
