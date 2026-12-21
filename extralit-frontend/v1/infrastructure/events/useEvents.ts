import type { DomainEvent, Handler } from "@codescouts/events";
import type { Class } from "ts-injecty";
import { useResolve } from "ts-injecty";
import { onMounted, onUnmounted, ref } from "vue";

export const useEvents = (...handlers: Array<Class<Handler<DomainEvent>>>) => {
  const resolved = ref([]);

  onMounted(() => {
    resolved.value = handlers.map((handler) => useResolve(handler));
  });

  onUnmounted(() => {
    resolved.value.forEach((handler) => handler.dispose());
  });
};
