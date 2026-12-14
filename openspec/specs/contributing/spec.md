# contributing Specification

## Purpose
Keep pull requests that change a user-facing page reviewable by showing the change.

## Requirements

### Requirement: PRC-001 UI pull requests show the change
A pull request that changes a page the user sees SHALL include at least one screenshot of the changed page, or a short video when the change is an interaction, in the pull request description. A pull request without a UI change SHALL NOT be required to include media.

#### Scenario: A pull request changes the search page
- **WHEN** a pull request changes the search page
- **THEN** its description shows a screenshot or a video of the changed page
