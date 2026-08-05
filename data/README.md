# INDI anonymized research data

The `raw` directory contains the anonymized Excel workbook provided with the
project. The `processed` directory contains normalized CSV files for transparent
inspection and reuse.

## Files

| File | Description |
|---|---|
| `prototype_specifications.csv` | Mass, dimensions, speed, autonomy and test notes |
| `motion_trials.csv` | Ten measurements for each movement command |
| `voice_trials.csv` | Quiet/noisy outcomes, response quality and latency |
| `user_trials.csv` | Anonymized participant-level task and rating data |
| `motion_summary.csv` | Mean, SD, bias, MAE and RMSE |
| `voice_summary.csv` | Recognition outcomes and valid latency summaries |
| `user_summary.csv` | Descriptive results by participant role |

## Important interpretation notes

- Acoustic conditions were qualitative; sound-pressure level was not measured.
- Voice latency is present only for valid recorded values.
- The user sample is exploratory and does not support population-level claims.
- Participant identifiers were generated solely for this release.
- Camera recordings are not included and were not analyzed as experimental data.
