# Repository Guidelines

## Project Structure & Module Organization

Keep source code in a clear top-level directory such as `src/`. Place tests beside the code they verify or in a dedicated `tests/` directory when cross-module coverage is easier to scan. Store static files, fixtures, and sample data in `assets/`, `public/`, or `fixtures/` as appropriate. Avoid adding new top-level folders unless they group a real, repeated concern.

## Build, Test, and Development Commands

Use the package or build tool already present in the repository. Common examples:

- `npm install` or `pnpm install`: install JavaScript dependencies when a `package.json` exists.
- `npm run dev`: start the local development server if defined.
- `npm test`: run the test suite if defined.
- `npm run build`: produce a production build if defined.

Before adding new scripts, check existing configuration files such as `package.json`, `Makefile`, `pyproject.toml`, or `Cargo.toml` and reuse established commands.

## Coding Style & Naming Conventions

Follow the style of nearby files first. Keep indentation, quote style, file naming, and export patterns consistent with the surrounding module. Prefer descriptive names over abbreviations: `UserProfile`, `createSession`, `exam-results.test.ts`. Keep functions small enough to read without introducing speculative abstractions.

## Testing Guidelines

Add or update the smallest test that proves behavior changed. Name tests after the behavior under test, for example `auth-login.test.ts` or `test_login.py`. If no test framework is configured, include a simple runnable check only when the changed logic is non-trivial.

## Commit & Pull Request Guidelines

This checkout does not expose Git history, so use clear imperative commit subjects such as `Add exam answer validation` or `Fix dashboard loading state`. Pull requests should include a short description, the commands run, linked issues when relevant, and screenshots for user-facing UI changes.

## Agent-Specific Instructions

Do not overwrite user work. Check whether files already exist before creating replacements, keep diffs focused, and prefer deleting unnecessary code over adding new layers.
