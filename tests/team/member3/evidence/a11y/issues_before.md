# De-duplicated issues - before

Issues reported by both tools are counted once.

| Screen | Rule | Impact | Found by | Nodes | Element (first) | User impact | Proposed fix |
|---|---|---|---|---|---|---|---|
| login | `errors-in-console` | n/a (Lighthouse) | Lighthouse | 1 | `page` | A failed request (HTTP 404) is logged on every page load. | Add a favicon (or <link rel='icon' href='data:,'>) so the browser stops requesting /favicon.ico. |
| login | `label` | critical | Lighthouse + axe-core | 2 | `input[type="text"]` | Screen-reader users hear 'edit text' with no name; voice-control users cannot target the field. | Give every input an accessible name: matching <label for>/id, or aria-label (e.g. aria-label='Quantity for SKU-1'). |
| login | `landmark-one-main` | moderate | axe-core | 1 | `html` | Screen-reader users cannot jump to the main content with a landmark shortcut. | Wrap the page's primary content in a single <main>. |
| login | `meta-description` | n/a (Lighthouse) | Lighthouse | 1 | `page` | Search engines show no summary of the page. | Add <meta name='description' content='...'>. (Low impact: the app is behind a login.) |
| login | `page-has-heading-one` | moderate | axe-core | 1 | `html` | No top-level heading to orient screen-reader users. | Use an <h1> for the page title. |
| login | `region` | moderate | axe-core | 3 | `h2` | Content outside landmarks is skipped by landmark navigation. | Put all visible content inside landmarks (<main>, <nav>, <header>, <footer>). |
| shop-dashboard | `landmark-one-main` | moderate | axe-core | 1 | `html` | Screen-reader users cannot jump to the main content with a landmark shortcut. | Wrap the page's primary content in a single <main>. |
| shop-dashboard | `landmark-unique` | moderate | axe-core | 1 | `#paginationControls1 > nav[aria-label="Page navigation"]` | Several identical 'Page navigation' landmarks cannot be told apart. | Give each pagination <nav> a distinct aria-label (e.g. 'Warehouse pages', 'Pending transfers pages'). |
| shop-dashboard | `meta-description` | n/a (Lighthouse) | Lighthouse | 1 | `page` | Search engines show no summary of the page. | Add <meta name='description' content='...'>. (Low impact: the app is behind a login.) |
| shop-dashboard | `page-has-heading-one` | moderate | axe-core | 1 | `html` | No top-level heading to orient screen-reader users. | Use an <h1> for the page title. |
| shop-dashboard | `region` | moderate | axe-core | 17 | `.row > .mb-4:nth-child(1)` | Content outside landmarks is skipped by landmark navigation. | Put all visible content inside landmarks (<main>, <nav>, <header>, <footer>). |
| mgr-dashboard | `label` | critical | Lighthouse + axe-core | 20 | `#updateModeToggle` | Screen-reader users hear 'edit text' with no name; voice-control users cannot target the field. | Give every input an accessible name: matching <label for>/id, or aria-label (e.g. aria-label='Quantity for SKU-1'). |
| mgr-dashboard | `landmark-one-main` | moderate | axe-core | 1 | `html` | Screen-reader users cannot jump to the main content with a landmark shortcut. | Wrap the page's primary content in a single <main>. |
| mgr-dashboard | `landmark-unique` | moderate | axe-core | 1 | `#paginationControls1 > nav[aria-label="Page navigation"]` | Several identical 'Page navigation' landmarks cannot be told apart. | Give each pagination <nav> a distinct aria-label (e.g. 'Warehouse pages', 'Pending transfers pages'). |
| mgr-dashboard | `meta-description` | n/a (Lighthouse) | Lighthouse | 1 | `page` | Search engines show no summary of the page. | Add <meta name='description' content='...'>. (Low impact: the app is behind a login.) |
| mgr-dashboard | `page-has-heading-one` | moderate | axe-core | 1 | `html` | No top-level heading to orient screen-reader users. | Use an <h1> for the page title. |
| mgr-dashboard | `region` | moderate | axe-core | 41 | `.row > .mb-4:nth-child(1)` | Content outside landmarks is skipped by landmark navigation. | Put all visible content inside landmarks (<main>, <nav>, <header>, <footer>). |

Total distinct issues: **17**
