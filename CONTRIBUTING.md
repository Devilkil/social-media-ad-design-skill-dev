# Contributing

Designers, copywriters and developers are all welcome. You don't need to code.

## Good ways to help

- **Report an overused idea** in a category you know well.
- **Suggest a reference** with a link, the original credit and one line on why it works.
- **Show a weak result**, with the prompt you used and what an art director would change.
- **Fix a bug** or a wrong fact.

[Open an issue](https://github.com/Devilkil/social-media-ad-design-skill/issues/new/choose) for any of these.

## Change something yourself

1. Fork the repository and make a branch.
2. Edit the files in `skills/social-media-ad-design/`.
3. Run the tests from the repository's main folder:

   ```bash
   python3 -m pip install -r skills/social-media-ad-design/requirements.txt
   python3 tests/run.py
   ```

   On Windows use `py` instead of `python3`. If you have neither Edge nor Chrome, also run `python3 -m playwright install chromium`.

4. Open a pull request that says what changed and why. For design changes, add a before and after image.

## House rules

- `SKILL.md` holds the workflow. Put detail in `references/`, so agents load it only when needed.
- Write principles, not instructions to copy an ad.
- Store links and notes only. Never add other people's images, client work or personal data such as email addresses.
- State real numbers, and say what wasn't checked.

## Releasing (maintainers)

1. Add the changes to `CHANGELOG.md`, under a heading such as `## [1.4.0]`.
2. Set the same version in `SKILL.md`, `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`. The tests check that they match.
3. Merge to `main`, then push a tag such as `v1.1.0`. GitHub runs the tests, builds the zip and publishes the release.

By contributing, you agree that your work is shared under the [MIT licence](LICENSE), and to follow the [code of conduct](CODE_OF_CONDUCT.md).
