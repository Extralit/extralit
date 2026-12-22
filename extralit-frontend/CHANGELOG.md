# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

<!--
These are the section headers that we use:
* "Added" for new features.
* "Changed" for changes in existing functionality.
* "Deprecated" for soon-to-be removed features.
* "Removed" for now removed features.
* "Fixed" for any bug fixes.
* "Security" in case of vulnerabilities.
-->

## [Extralit] [Unreleased](https://github.com/extralit/extralit/compare/v0.6.1...v0.6.2)

### Added

- Loading indicator on sign-in form button to provide visual feedback during authentication requests.

### Changed

- Linting uses the `@cloudflare/oxlint-config` preset, and lint errors now block commits. Developing the
  frontend requires Node.js 22.18+ on 22.x, or 24+.
- Text and chat fields without Markdown show their value as written, so `<LOD` or `<br />` appears literally. Badges,
  tooltips and dataset names in the settings do the same.

### Fixed

- Copying to the clipboard falls back to `execCommand` when the browser rejects the Clipboard API call.
- `InternalPage` no longer renders literal `here is the header` / `here is the page header` /
  `here is the page content` placeholder copy. These were dev-scaffolding slot fallbacks, and any
  page that fills only some of the three slots (e.g. `/extractions`, which supplies `header` and
  `page-content` but no `page-header`) showed the unfilled slot's placeholder as real page copy.
- Import tables (`BaseSimpleTable`) work again after #171 ([#251](https://github.com/Extralit/extralit/issues/251)):
  - A table that mounts before its rows arrive is built, with its placeholder, instead of staying blank.
  - Rows update when the data changes, so the import preview's search and status filter apply.
  - Clicking a row in Import History opens that import's details: `RenderTable` now emits `row-click`, and the
    home page no longer navigates to `/new/import/undefined`.
  - File names, references and other imported values are escaped instead of being rendered as HTML.
  - Reloading rows keeps the current page, e.g. when changing a status on Import Analysis.
  - Tables no longer fetch a `simple-table` schema, which failed with an error toast.
  - Per-table `options` (height, layout, pagination, placeholder) and the `validators` prop apply.
  - Read-only tables lose the row drag handle, row numbers and the greyed-out edit menu.
  - The component's styles apply: they were unscoped, so every `:deep()` rule was dropped.

## [Extralit] [v0.6.1](https://github.com/extralit/extralit/compare/v0.5.0...v0.6.1)

### Added

- Incremental Dataset Import: new `DatasetUpdateDialog` and update workflow in `DatasetConfigurationForm` to update existing datasets with imported data

### Changed

- Refactored the frontend to use a single fetchDocument method that queries documents by any identifier and workspace, replacing the previous fetchDocumentByID and fetchDocumentByPubmedID methods. The view model and use case now expect and handle the new API response format
- Renamed `DatasetConfigurationDialog` to `DatasetCreateDialog` and improved TypeScript typings and prop validations across configuration components
- Improved button area layout, dialog interactions, and hid questions section during update flow to avoid unintended edits

## [Extralit] [0.6.0](https://github.com/extralit/extralit/compare/v0.4.1...v0.6.0)

### Added

- Papers Library Importer: Added full import workflow for bulk document ingestion via BibTeX and PDF upload.
- Added ImportModal full-page workflow with multi-step navigation for document import.
- Implemented BibTeX parsing and file-to-reference matching in ImportBibUpload and ImportPdfUpload components.
- Added ImportAnalysisTable for backend import status preview and selection (Add/Update/Skip).
- Implemented sequential batch upload with ImportBatchProgress and live progress tracking.
- Added ImportSummary and ImportHistory components for import results and log viewing.
- Created BaseSimpleTable for generic tabular data display.
- Enhanced workspace selection and integration with import features.

### Changed

- Renamed `argilla-frontend/` → `extralit-frontend/` (entire frontend directory)
- Updated route new dataset view from `/{dataset.repoId}` to `/new/hf/{dataset.repoId}` to prevent url conflicts.
- Improved import modal navigation and state persistence across steps.
- Updated workspace selection UI for single workspace mode.
- Enhanced error handling and validation for BibTeX and PDF uploads.

### Fixed

- Fixed PDF-to-reference matching and error reporting in import workflow.
- Fixed UI state restoration when navigating between import steps.

## Changed

## [Argilla] [2.8.0](https://github.com/argilla-io/argilla/compare/v2.7.1...v2.8.0)

### Added

- Added Japanese language ([#5816](https://github.com/argilla-io/argilla/pull/5816)). Contributed by @Tomoya-Matsubara.

## [Argilla] [2.7.1](https://github.com/argilla-io/argilla/compare/v2.7.0...v2.7.1)

### Fixed

- Fixed error when requesting dataset info the datasets-viewer API. ([#5804](https://github.com/argilla-io/argilla/pull/5804))

## [Argilla] [2.7.0](https://github.com/argilla-io/argilla/compare/v2.6.0...v2.7.0)

## [Argilla] [2.6.0](https://github.com/argilla-io/argilla/compare/v2.5.0...v2.6.0)

### Added

- Add share progress feature ([#5727](https://github.com/argilla-io/argilla/pull/5727))
- Added feature to export datasets from Argilla to Hugging Face hub from the UI ([#5730](https://github.com/argilla-io/argilla/pull/5730))

### Fixed

- Improved performance and accessibility ([#5724](https://github.com/argilla-io/argilla/pull/5724))
- Fixed dataset update date information in the dataset list ([#5741](https://github.com/argilla-io/argilla/pull/#5741))

## [Argilla] [2.5.0](https://github.com/argilla-io/argilla/compare/v2.4.1...v2.5.0)

### Added

- Add new dataset list page ([#5684](https://github.com/argilla-io/argilla/pull/5684))
- Add a high-contrast theme & improvements for the forced-colors mode. ([#5661](https://github.com/argilla-io/argilla/pull/5661))
- Add English as the default language and add language selector in the user settings page. ([#5690](https://github.com/argilla-io/argilla/pull/5690))

### Fixed

- Assign field to span question on dataset creation. ([#5717](https://github.com/argilla-io/argilla/pull/5717))
- Fixed visible_options when updating question setting. ([#5716](https://github.com/argilla-io/argilla/pull/5716))
- Fixed highlighting on same record ([#5693](https://github.com/argilla-io/argilla/pull/5693))

## [Extralit] [0.4.0](https://github.com/extralit/extralit/compare/v0.3.0...v0.4.0)

### Fixed

- Fixed ES index type for TableField and TableQuestion

## [Extralit] [0.3.0](https://github.com/extralit/extralit/compare/v0.2.3...v0.3.0)

### Added

- Added support for `TableField` for table fields.
- Added `TableQuestion` to support table questions.

### Fixed

- Fixed use_table setting update in `TextField`

### Changed

- Refactored `argilla-frontend/components/base/base-render-table/RenderTable.vue` to add `TableData`, `Validation`, `Extraction` entities.

## [Argilla] [2.4.1](https://github.com/argilla-io/argilla/compare/v2.4.0...v2.4.1)

### Added

- Added redirect to error page when repoId is invalid ([#5670](https://github.com/argilla-io/argilla/pull/5670))

### Fixed

- Fixed redirection problems after users sign-in using HF OAuth. ([#5635](https://github.com/argilla-io/argilla/pull/5635))
- Fixed highlighting of the searched text in text, span and chat fields ([#5678](https://github.com/argilla-io/argilla/pull/5678))
- Fixed validation for rating question when creating a dataset ([#5670](https://github.com/argilla-io/argilla/pull/5670))
- Fixed question name based on question type when creating a dataset ([#5670](https://github.com/argilla-io/argilla/pull/5670))

## [Argilla] [2.4.0](https://github.com/argilla-io/argilla/compare/v2.3.0...v2.4.0)

### Added

- Added new dataset configurator to import datasets from Hugging Face using Argilla UI. ([#5532](https://github.com/argilla-io/argilla/pull/5532))
- Improve Accessibility for Screenreaders ([#5634](https://github.com/argilla-io/argilla/pull/5634))

### Fixed

- Refine German translations and update non-localized UI elements. ([#5632](https://github.com/argilla-io/argilla/pull/5632))

## [Argilla] [2.3.0](https://github.com/argilla-io/argilla/compare/v2.2.0...v2.3.0)

### Added

- Added new field `CustomField`. ([#5462](https://github.com/argilla-io/argilla/pull/5462))

### Fixed

- Fix autofill form on sign-in page. ([#5522](https://github.com/argilla-io/argilla/pull/5522))
- Support copy on clipboard for no secure context. ([#5535](https://github.com/argilla-io/argilla/pull/5535))

## [Argilla] [2.2.0](https://github.com/argilla-io/argilla/compare/v2.1.0...v2.2.0)

### Added

- Added `Required/Optional` label on `Field dataset settings tab` and `Question dataset settings tab`. ([#5394](https://github.com/argilla-io/argilla/pull/5394))
- Added new `ChatField`. ([#5376](https://github.com/argilla-io/argilla/pull/5376))

## [Argilla] [2.1.0](https://github.com/argilla-io/argilla/compare/v2.0.1...v2.1.0)

### Added

- Added `DarkMode` ([#5412](https://github.com/argilla-io/argilla/pull/5412))
- Added new `empty queue messages` ([#5403](https://github.com/argilla-io/argilla/pull/5403))
- Added `HTML Sandbox` to support external and custom CSS and Javascript in fields ([#5353](https://github.com/argilla-io/argilla/pull/5353))
- Added `Spanish` languages ([#5416](https://github.com/argilla-io/argilla/pull/5416))
- Added new `ImageField` supporting URLs and Data URLs. ([#5279](https://github.com/argilla-io/argilla/pull/5279))

> [!NOTE]
> For older versions, please review the argilla/CHANGELOG.md and argilla-server/CHANGELOG.md files.
