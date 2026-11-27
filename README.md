# Ads Weekly Report — Claude skill demo

Turn a Meta Ads or Google Ads CSV into a Markdown performance recap for an ecommerce or paid-media client. The bundled Python helper calculates spend, ROAS, CPA, and CTR from the underlying totals rather than averaging platform ratios. A second CSV adds week-over-week changes; the report ranks top and bottom performers at the export's level and suggests three next actions.

**Demo only.** The included [sample report](examples/report.md) and CSVs use synthetic data. The [gallery](docs/gallery.png) is a mockup using the script's actual sample output, not a client result or a Claude screenshot.

## Install

- **Claude.ai:** Download [ads-weekly-report.zip](ads-weekly-report.zip). In Claude, enable code execution and file creation under Settings → Capabilities. In Customize → Skills, choose **+**, then **Upload a skill**, select the ZIP, and make sure the skill is enabled. Availability can depend on plan and workspace settings.
- **Claude Code:** Clone or download this repository, then from the repository root run:

  ```sh
  mkdir -p ~/.claude/skills
  cp -R ads-weekly-report ~/.claude/skills/
  ```

  The installed path should be `~/.claude/skills/ads-weekly-report/SKILL.md`. The included script uses Python 3.9+ and only the standard library.

## Try it

In Claude.ai, attach both [synthetic Meta exports](examples/) and try:

> Use Ads Weekly Report to recap June 8–14 vs June 1–7 using the attached current and previous CSVs. The account is in USD; use purchases and purchase conversion value.

In Claude Code, give Claude the same prompt and the paths to the files. To reproduce the sample without Claude, run from the repository root:

```sh
python3 ads-weekly-report/scripts/report.py examples/meta-current-synthetic.csv \
  --previous examples/meta-previous-synthetic.csv --currency USD
```

[Google Ads synthetic data](examples/google-current-synthetic.csv) works with the same command using that file and omitting `--previous`.

## Export notes

- Use comma-delimited UTF-8 CSVs with decimal points. Use one row per uniquely named campaign, ad set/ad group, or ad, with no demographic, date, or placement breakdowns. Remove unnamed summary rows. The report can't infer ad rankings from campaign-level data.
- Include spend, impressions, clicks, the conversion count, and matching conversion value. If your export headers aren't recognized, rename the corresponding columns to `Campaign,Spend,Impressions,Clicks,Conversions,Conversion Value` (or use `Ad` or `Ad group` instead of `Campaign`). Use zero for confirmed zero values, not for unknown or omitted data.
- Compare equal-length periods for the same account, currency, reporting level, click type, conversion event, and attribution settings. Use a metric that matches the goal: for example, use purchase count and purchase conversion value for an ecommerce campaign. The script does not merge currencies or verify attribution settings.
- Relative percentage changes use the previous value as the baseline; CTR changes are in percentage points. Rankings use current ROAS for entities with spend. Review the generated recommendations before sharing or acting on them.

## Test

```sh
python3 -m unittest discover -s tests -v
```

Need a custom skill for your agency? Hire me on Upwork: https://www.upwork.com/freelancers/~01871c2998fc3ba0f3
