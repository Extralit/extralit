import cloudflare from "@cloudflare/oxlint-config";
import { defineConfig } from "oxlint";
import type { DummyRuleMap } from "oxlint";

const off = (rules: Array<string>) => Object.fromEntries(rules.map((rule) => [rule, "off" as const]));

// Preset rules the existing code does not pass yet. Remove one, fix its findings, commit.
const pendingRules = off([
  "@nkzw/no-instanceof",
  "eqeqeq",
  "import/no-namespace",
  "no-console",
  "no-promise-executor-return",
  "no-unused-expressions",
  "no-useless-assignment",
  "oxc/no-accumulating-spread",
  "quality/no-array-filter-map",
  "quality/no-chained-type-assertions",
  "quality/no-unknown-returns",
  "quality/no-unsafe-dictionary-type",
  "typescript/await-thenable",
  "typescript/no-misused-promises",
  "typescript/no-misused-spread",
  "typescript/no-non-null-assertion",
  "typescript/no-unsafe-argument",
  "typescript/no-unsafe-assignment",
  "typescript/no-unsafe-call",
  "typescript/no-unsafe-member-access",
  "typescript/no-unsafe-return",
  "typescript/no-unsafe-type-assertion",
  "typescript/return-await",
  "typescript/switch-exhaustiveness-check",
  "typescript/unbound-method",
  "unicorn/consistent-function-scoping",
  "unicorn/no-abusive-eslint-disable",
  "unicorn/prefer-array-index-of",
  "unicorn/prefer-array-some",
  "unicorn/prefer-native-coercion-functions",
  "unicorn/prefer-number-properties",
  "unicorn/prefer-structured-clone",
]);

// Matches a layer directory imported through an alias (~/pages/x) or a relative path (../../pages/x).
const forbidImports = (names: Array<string>, message: string): DummyRuleMap => ({
  "no-restricted-imports": [
    "error",
    { patterns: [{ regex: `^(?:(?:~~?|@@?)/|(?:\\.\\.?/)+)(?:${names.join("|")})(?:/|$)`, message }] },
  ],
});

export default defineConfig({
  extends: [cloudflare],
  plugins: ["vue"],
  env: { ...cloudflare.env, vitest: true },
  // tsrs cannot resolve .vue imports, so its compiler errors are false positives; vue-tsc owns type checking.
  options: { ...cloudflare.options, typeCheck: false, reportUnusedDisableDirectives: "warn" },
  globals: {
    $nuxt: "readonly",
    defineNuxtPlugin: "readonly",
    defineNuxtRouteMiddleware: "readonly",
    definePageMeta: "readonly",
    navigateTo: "readonly",
    abortNavigation: "readonly",
    useNuxtApp: "readonly",
    useRuntimeConfig: "readonly",
    useRoute: "readonly",
    useRouter: "readonly",
    useState: "readonly",
    useCookie: "readonly",
    useHead: "readonly",
    useSeoMeta: "readonly",
    useError: "readonly",
    createError: "readonly",
    clearError: "readonly",
    showError: "readonly",
    defineProps: "readonly",
    defineEmits: "readonly",
    defineExpose: "readonly",
    defineModel: "readonly",
    defineOptions: "readonly",
    defineSlots: "readonly",
    withDefaults: "readonly",
  },
  ignorePatterns: [
    ...cloudflare.ignorePatterns,
    "dist/**",
    ".nuxt/**",
    ".output/**",
    "demo/**",
    "static/**",
    "types/generated/**",
  ],
  rules: {
    // React's hook rules misfire on Vue composables, which share the use* naming.
    ...off(Object.keys(cloudflare.rules).filter((rule) => rule.startsWith("react/"))),
    "no-unassigned-vars": "error",
    "no-constant-binary-expression": "warn",
    "no-unused-vars": [
      "warn",
      {
        args: "none",
        fix: { imports: "safe-fix", variables: "off" },
        ignoreRestSiblings: true,
        varsIgnorePattern: "^_",
      },
    ],
    "preserve-caught-error": "warn",
    // vi.importActual<typeof import("x")>() has no import-statement equivalent.
    "typescript/consistent-type-imports": ["error", { disallowTypeAnnotations: false }],
    "typescript/no-explicit-any": "warn",
    // Without strictNullChecks every `!` looks redundant, and --fix would strip them all.
    "typescript/no-unnecessary-type-assertion": "off",
    // Its --fix also rewrites NodeLists, which have no .at().
    "unicorn/prefer-at": "off",
    // Its --fix would otherwise rewrite the <meta charset> in nuxt.config.ts to "utf8".
    "unicorn/text-encoding-identifier-case": ["error", { withDash: true }],
    "vue/no-arrow-functions-in-watch": "error",
    "vue/no-async-in-computed-properties": "error",
    "vue/no-computed-properties-in-data": "error",
    "vue/no-deprecated-data-object-declaration": "error",
    "vue/no-deprecated-delete-set": "error",
    "vue/no-deprecated-destroyed-lifecycle": "warn",
    "vue/no-deprecated-events-api": "error",
    "vue/no-deprecated-model-definition": "error",
    "vue/no-deprecated-props-default-this": "error",
    "vue/no-deprecated-vue-config-keycodes": "error",
    "vue/no-dupe-keys": "error",
    "vue/no-export-in-script-setup": "error",
    "vue/no-expose-after-await": "error",
    "vue/no-lifecycle-after-await": "error",
    "vue/no-reserved-component-names": "error",
    "vue/no-reserved-keys": "error",
    "vue/no-reserved-props": "error",
    "vue/no-shared-component-data": "error",
    "vue/no-side-effects-in-computed-properties": "warn",
    "vue/no-watch-after-await": "error",
    "vue/prefer-import-from-vue": "error",
    "vue/require-prop-type-constructor": "warn",
    "vue/require-render-return": "error",
    "vue/require-slots-as-functions": "error",
    "vue/return-in-computed-property": "warn",
    "vue/return-in-emits-validator": "error",
    "vue/valid-define-emits": "error",
    "vue/valid-define-options": "error",
    "vue/valid-define-props": "error",
    "vue/valid-next-tick": "warn",
    "vue/component-definition-name-casing": "warn",
    "vue/prop-name-casing": "warn",
    "vue/require-default-prop": "warn",
    "vue/require-prop-types": "warn",
    "vue/no-multiple-slot-args": "warn",
    "vue/no-required-prop-with-default": "warn",
    ...pendingRules,
  },
  overrides: [
    {
      files: ["components/base/**"],
      rules: forbidImports(
        ["components/features", "features", "pages", "layouts"],
        "Base components are shared building blocks. Take the feature data through props, slots or events."
      ),
    },
    {
      files: ["v1/domain/**"],
      rules: forbidImports(
        ["components", "composables", "layouts", "pages", "plugins"],
        "The domain layer does not know about the UI. Return data from the use case and let the component handle it."
      ),
    },
    {
      files: ["**/*.{ts,tsx,mts,cts}"],
      rules: {
        "no-unused-expressions": "error",
        "typescript/no-namespace": ["error", { allowDeclarations: true }],
        "typescript/no-this-alias": "error",
      },
    },
    {
      files: ["v1/domain/entities/question/Suggestion.ts"],
      rules: { "no-unused-private-class-members": "off" },
    },
    {
      // Global component names are aliases; the fixer would rename them into duplicates.
      files: ["plugins/**"],
      rules: { "vue/component-definition-name-casing": "off" },
    },
    {
      // Mocks called with `new` need a function; an arrow throws "not a constructor".
      files: ["**/*.{test,spec}.{js,ts}"],
      rules: { "prefer-arrow-callback": "off" },
    },
    {
      // Never linted before the preset was adopted.
      files: [
        "e2e/**",
        "components/base/base-render-table/**",
        "v1/domain/entities/document/Document.ts",
        "v1/domain/usecases/get-extraction-completion-use-case.ts",
      ],
      rules: off([
        "typescript/ban-ts-comment",
        "no-var",
        "prefer-const",
        "no-prototype-builtins",
        "no-useless-escape",
        "no-unsafe-finally",
        "no-empty-pattern",
      ]),
    },
  ],
});
