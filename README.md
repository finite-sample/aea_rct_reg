## Analyzing the AEA RCT Registry

The March 2025 archive contains 10,055 distinct trial IDs. One entry, `AEARCTR-0010989`, appears twice with identical information. We count it once throughout.

### When were the experiments scheduled to start?

![Cumulative number of trials with planned starts from 2010 onward](cumulative_rows_by_start_date.png)

The figure includes 9,751 trials with planned start dates from January 2010 onward, regardless of status. Some dates fall after the archive was collected. The line counts scheduled starts, including trials that may never have begun.

### Where are the experiments taking place?

Of the 9,016 trials that list a country, 407 list more than one. We count a trial once in each country it lists, even when it names several sites there. Shares across all countries can therefore sum to more than 100%. Another 1,039 trials list no country.

| Country | Trials | Share of trials listing a country |
|---|---:|---:|
| United States | 2,205 | 24.46% |
| Germany | 817 | 9.06% |
| India | 592 | 6.57% |
| United Kingdom | 387 | 4.29% |
| China | 381 | 4.23% |

### How large were the planned samples?

The registry asks for planned observations. A student, a household and a household-minute are different units. Here are the five most common unit labels among the counts we could use. The medians describe only trials in the corresponding row.

| Unit as reported | Trials | Median planned observations |
|---|---:|---:|
| Individuals | 901 | 1,400 |
| Students | 364 | 1,515.5 |
| Households | 330 | 2,400 |
| Participants | 172 | 500 |
| Subjects | 102 | 405 |

The archived coding file has a sample size for 5,657 trials and leaves 4,398 blank. For 4,103 trials, the code matches a single whole number in the planned observations field, optionally followed by a one-word label. We use [30 additional readings](sample_size_reviews.csv) tied to trial IDs. For example, `3*72` means 216 observations, and `300 m-turk workers` means 300 workers. The remaining 1,524 codes need review. Of the 4,133 counts used, 2,909 have a unit label. We keep different labels separate and exclude unlabeled counts from the table.

### Reproduce

Run the [notebook](aea_rct.ipynb) with Python, pandas and Matplotlib. It reads the archived `trials.json` and `trials.csv` without changing them. The country and sample tables cover all start dates. Run `python3 registry.py` to rebuild the figure and `python3 -m unittest` to run the checks.

To record a review, add the trial ID, original planned text (trimmed), count, unit if stated and reason to `sample_size_reviews.csv`. The analysis stops on conflicting records, unmatched IDs or a review whose source text has changed. The notebook shows which codes still need review.
