# SmartLab Automation — Execution Summary

> Updated automatically after each CI/CD pipeline run.

---

## REPORT 1 — Executable Tests

These tests cover actual implemented functionality. Pass% is calculated from these only.

| Metric | Value |
|---|---|
| Total Executable Test Cases | 230 |
| Executed | (populated after CI run) |
| Passed | (populated after CI run) |
| Failed | (populated after CI run) |
| Skipped | (populated after CI run) |
| Pass % | passed ÷ (passed + failed) × 100 |

### Executable Test Suites

| Suite | Test Class | Tests | Coverage |
|---|---|---|---|
| Native: Navigation | NavigationTest | 30 | Android DrawerLayout, BottomNav, 4 fragments |
| Native: UI/Accessibility | UIAccessibilityTest | 30 | Content descriptions, layouts, themes |
| Native: Performance | PerformanceSmokeTest | 20 | Launch time, navigation speed, stability |
| Native: Error Handling | ErrorHandlingTest | 20 | Crash resistance, back-press, lifecycle |
| WebView: Streamlit Nav | StreamlitNavigationTest | 20 | Sidebar radio, 5 modules, brand, footer |
| WebView: Dashboard | DashboardTest | 20 | Hero, 4 metric cards, 4 module cards |
| WebView: Buffer Prep | BufferPreparationTest | 20 | 6 inputs, calculate, 3 results, CSV download |
| WebView: Unit Converter | UnitConverterTest | 20 | 2 selectboxes, number input, live conversion |
| WebView: Media Prep | MediaPreparationTest | 20 | selectbox, inputs, create record, CSV download |
| WebView: Growth Sim | GrowthSimulatorTest | 20 | 6 inputs, validation, chart, CSV download |
| WebView: Context | WebViewTest | 20 | WEBVIEW context switching, offline handling |
| **Total** | | **230** | |

---

## REPORT 2 — Blocked Test Catalogue

These 210 test cases are **excluded from all execution metrics**. The features they target do not exist anywhere in the SmartLab codebase (`app.py` + `MainActivity.kt`).

| Module | Blocked | Absent Feature | Unblock Action |
|---|---|---|---|
| Authentication | 40 | Login system | Add streamlit-authenticator or native login |
| Authorization | 30 | RBAC/user roles | Implement role-based access control |
| Registration | 20 | Registration screen | Add registration form + backend |
| Profile Management | 20 | User profiles | Add profile screen + user data model |
| Search | 20 | Search functionality | Add st.text_input search + data layer |
| Filters | 20 | Filter UI | Add filter controls to a data list |
| Session Management | 20 | Auth sessions/tokens | Implement sessions (needs Auth first) |
| Notifications | 20 | Notification system | Add NotificationChannel or FCM |
| File Upload | 20 | File upload | Add st.file_uploader or native picker |
| **Total** | **210** | | |

**None of these 210 tests count toward pass rate, executed count, or any executable metric.**

The full catalogue with individual test IDs, priorities, and detailed unblock requirements is in:
- `Blocked_Test_Catalogue.xlsx` (CI artifact)
- `data/blocked-test-catalogue.json` (source)

---

## Links

- [HTML Execution Report](execution-report.html)
- [JSON Results](execution-results.json)
- [GitHub Repository](https://github.com/Sahanan206/pdd-app)
- [GitHub Pages](https://sahanan206.github.io/pdd-app/reports/latest/execution-report.html)
