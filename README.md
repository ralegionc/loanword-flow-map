# Loanword flow map

Which languages gave words to which, when, and did any pair ever swap roles? Every
etymology on English Wiktionary, turned into 301,571 loan events, 252,811 of them used
here across 1,259 languages, each dated by the stage of the language that took the word
in. A 140 MB download, about a minute for the main analysis, a few more for the
sensitivity sweep.

**Headline: lenders almost never become borrowers.** Of the 66 language pairs with
enough loans between them to compare two eras, three reversed direction between the
Middle Ages and the modern era, after a correction for testing all 66. In each, the
medieval lender was overtaken by a language that used to borrow from it. The cleanest
is **Dutch and English**: in 1100-1500, Dutch mattered 8.0 times more to English
borrowing than English did to Dutch (95% CI 4.1 to 24.9); after 1500, English matters
**18.9 times more** to Dutch (16.7 to 21.3). It holds using only loans an editor
explicitly marked as borrowings, and in 15 of 16 alternative analyses. The other two
are Czech and Polish, and Dutch and German. The famous cases are the ones that do not
reverse. French supplied 76% of Middle English's loans and still leads English after
1500, by 1.6 times rather than 24. Chinese supplied 97% of early Japanese loans; after
1500 the two are roughly even, Chinese 1.3 times ahead on all loans and Japanese 1.5
times ahead on explicit ones.

![each language's main lender, by era](figures/fig1_map.png)

## Running it

```bash
pip install -r requirements.txt
```

```bash
python fetch.py
```

```bash
python build_events.py && python build_events.py --attach deepest && python flows.py && python flows.py --explicit
```

```bash
python sensitivity.py && python figures.py && python report.py > out/summary.md
```

```bash
python -m pytest
```

`fetch.py` downloads the etymology table (140 MB) into `data/`. `report.py` prints every
number quoted below. The tests need none of the data.

## What the pieces do

| file | role |
|---|---|
| `fetch.py` | downloads the parsed Wiktionary etymology table and the language-code list |
| `languages.py` | every modelling choice about languages: which names are stages of one language, which language descends from which, when each stage was spoken, which donors are learned, where to draw them |
| `build_events.py` | walks each entry's etymology in written order and extracts one borrowing event: which stage of which language took the word, and from whom |
| `flows.py` | dates each event, spreads it over its window, computes per-receiver shares, the succession of donors, the direction index for every pair with its bootstrap, and the corrected reversal test |
| `sensitivity.py` | reruns the reversal test sixteen times, changing one choice each time |
| `sample_check.py` | draws a stable random sample of events for checking by hand |
| `figures.py` | the five figures |
| `report.py` | prints every number in this README from the saved outputs |
| `tests/` | the walk, the dating rules and the reversal test, as worked examples |

## Where the numbers come from

[etymology-db](https://github.com/droher/etymology-db) parses every etymology template
on English Wiktionary into one row per relation: 4.2 million rows, each saying that a
term in some language was inherited from, borrowed from, derived from, or built out of
something else.

**The hard part is the Middle Ages.** The obvious method, one event per "borrowed from"
template, finds 209,148 loans, but it dates only 7,157 of them to 1100-1500, because
Wiktionary rarely writes "Middle English borrowed this from Old French". It writes, on
the English page,

    From Middle English beef, from Anglo-Norman beof, Old French buef, from Latin bōs

which is an inheritance followed by a plain "derived from". The loan is the first hop
that leaves the English line, and it happened during Middle English. So
`build_events.py` walks each entry in the order it was written. A hop back to an earlier
stage of the same language moves the walk back in time. A borrowing template into
another language is an explicit event. A "derived from" into another language is an
inferred event, unless that language is an ancestor (Latin for Spanish, Sanskrit for
Oriya), where inherited and learned cannot be told apart. An inheritance from elsewhere,
a proto-language, or an affix or compound row first means the word was not borrowed at
this end. Only the first event per entry is kept. That adds 92,423 inferred loans to the
209,148 explicit ones and raises the loans dated to 1100-1500 to 18,688.

**Dating.** Wiktionary gives no years, but it does say which stage of a language a word
belongs to, and stages have conventional dates. A Middle English loan entered between
1150 and 1500, and if the donor was Old French, before 1400. `languages.window` takes the
overlap of the receiving stage and the donor stage, with two refinements set out in its
docstring: a learned donor (Latin, Ancient Greek, Sanskrit) only bounds the date from
below, and a modern-stage page citing a dead donor ("Swedish, from Middle Low German")
opens the window back to the latest earlier stage, because Wiktionary often skips the Old
Swedish form. 189,830 events (75% of those used) get a window. Each is spread evenly over
it and split between three eras, before 1100, 1100-1500 and after 1500, in proportion to
the overlap; archaeologists call this aoristic analysis. The eras are broad because
nothing finer is identified: for most languages the modern stage runs from 1500 to now.

**Shares, not counts.** English Wiktionary records 28,517 dated modern loans into
Romanian and 1,279 into Russian. That is editors, not history. So every comparison is
made on shares: s(A to B) is the fraction of B's loans in an era that came from A, and a
language needs at least 30 dated loans in an era to have shares at all (25 languages
qualify before 1100, 39 in 1100-1500, 65 after 1500). For a pair,

    D = log10( s(A to B) / s(B to A) )

is positive when A matters more to B's borrowing than B does to A's. Its standard error
comes from a Poisson(1) multiplier bootstrap over events, 300 times; each event is a
different dictionary entry, so there is nothing to cluster on.

**A reversal has to survive the number of pairs tested.** A pair needs at least 20 loans
between the two languages in an era to have a direction there, and 66 pairs have one in
two or more eras. A pair reverses when D is positive in one era and negative in another,
and both halves have to hold, so its p-value is the larger of the two (an
intersection-union test), multiplied by the number of era pairs it could have reversed
across. Holm's procedure then controls the chance of any false reversal among the 66 at
5%. The uncorrected rule, a 95% interval excluding zero in each era, finds one more.

**Three filters run first.** 47,608 proper nouns go ("English *Scholtes*, from German"):
surnames and place names track migration and maps, not vocabulary. That filter works only
in cased scripts, and not in German, which capitalises every noun, so a second one removes
1,152 orthographic borrowings, a template that copies a written form rather than a word.
In this data they are mostly Japanese place, company and era names written in Chinese
characters (鹿兒島, 三菱, 文久), and Sumerograms in Akkadian. Left in, they manufacture a
Chinese and Japanese reversal (below). The third drops donors that are language families
("from a Turkic language") and constructed languages.

## 1. Who lent to the typical language

Each language with enough loans counts once, however well it is documented:

| era | first | second | third |
|---|---|---|---|
| before 1100 (25 languages) | Latin 22.4% [21.4, 23.3] | Greek 21.5% [20.5, 22.6] | Sanskrit 7.8% |
| 1100-1500 (39) | French 12.8% [12.2, 13.4] | Arabic 11.8% [11.3, 12.3] | Greek 10.0% |
| after 1500 (65) | Latin 16.6% [16.1, 17.0] | English 16.4% [15.9, 16.8] | French 11.1% |

![succession](figures/fig2_succession.png)

The classical pair holds the first era. In the second, six donors sit within four points
of each other (French, Arabic, Greek, Low German 9.8%, Persian 9.4%, Latin 9.2%), which is
what a world of regional prestige languages looks like: no single lender, but a French
sphere, an Arabic and Persian sphere, and a Hanseatic one. After 1500 the field narrows to
two again, and which of Latin and English comes first depends on the method: counting
only explicit borrowing templates, English leads with 18.8% against Latin's 12.4%. That
gap is the known bias of the inferred events (see the hand check), which credit Latin
and Greek with loans that came through French or German.

## 2. Each language's main lender

The map shows each language's largest donor per era, and a second one when it supplied
at least a quarter. Most of it is textbook history, recovered without being told:

- **Arabic and Persian** in 1100-1500: Arabic supplies 86.5% of Persian's dated loans and
  61.4% of Ottoman Turkish's; Persian supplies 81.8% of Bengali's and 78.0% of Punjabi's.
- **The Hanseatic League.** In 1100-1500, Middle Low German supplies 90.1% of Norwegian's
  dated loans, 89.3% of Danish's and 85.9% of Swedish's. After 1500, about 7% of each.
- **Japanese**: Chinese supplies 96.7% before 1100, English 69.1% after 1500. Korean has
  the same modern profile (English 70.2%).
- **Empires after 1500**: French is the top donor of Vietnamese (44.6%), Russian of
  Armenian (56.3%) and Mongolian (47.9%), Polish of Belarusian (63.4%), Danish of
  Icelandic and Faroese, and Spanish of every one of Nahuatl's 47 dated loans.

The per-era table for every language with shares is in `out/summary.md`.

## 3. Three pairs swapped

| pair | earlier era | later era | explicit loans only, later era | p, Holm |
|---|---|---|---|---|
| Czech and Polish | 1100-1500: Czech 9.3x [6.1, 13.6] | after 1500: Polish 4.1x [2.5, 7.8] | Polish 2.2x [1.2, 4.6] | 0.00006 |
| Dutch and German | 1100-1500: Dutch 2.4x [1.6, 3.6] | after 1500: German 4.2x [3.4, 5.4] | German 3.1x [2.3, 4.5] | 0.0006 |
| Dutch and English | 1100-1500: Dutch 8.0x [4.1, 24.9] | after 1500: English 18.9x [16.7, 21.3] | English 21.7x [18.7, 25.1] | 0.002 |

"Dutch 8.0x" means Dutch's share of English loans was eight times English's share of
Dutch loans. Behind the ratios: Middle Dutch gave Middle English about 179 dated loans
(2.5% of 7,167; *pump*, *snack*, *loiter*, *golf*) against 4 the other way, and after
1500 English supplies 19.8% of Dutch loans while Dutch supplies 1.0% of English's.
Czech gave Old Polish 7.2% of its medieval loans and took none in return; after 1500 the
flow is small but runs the other way. Dutch and German traded about 50 loans each way in
1100-1500, but German borrowed less overall, so those 50 were 7.9% of German's loans and
3.3% of Dutch's; German has led since.

![reversals](figures/fig3_reversals.png)

**How strong is each?** Only Dutch and English survives in full when the inferred events
are thrown away: both eras, Dutch 10.8x [7.5, 14.5] then English 21.7x. For the other two,
the later era replicates on explicit loans alone, but the earlier era cannot be tested,
because the medieval loans are almost all inferred from chains and fewer than 30
explicit ones remain. That is missing evidence, not contrary evidence: the explicit-only
run never points the other way.

The uncorrected rule finds a fourth pair, English and Old Norse (Old English 3.8x more
important to Old Norse before 1100, Old Norse 1.7x more important to English after). Its
p-value is 0.025 before the correction and 1.0 after. It rests on 33 loans in the early
era, a receiving language with 42 dated loans in total, and a choice in
`build_events.attach` that dates Norse loans written on Middle English pages to Middle
English. The correction is doing its job.

## 4. The ones that only closed the gap

| pair | before 1100 | 1100-1500 | after 1500 |
|---|---|---|---|
| Chinese and Japanese | Chinese 438x [183, 1366] | Chinese 383x [346, 416] | Chinese 1.3x [1.1, 1.6] |
| English and French | too few loans | French 23.7x [17.0, 37.6] | French 1.6x [1.5, 1.7] |
| Arabic and Spanish | Arabic 122x [64, 320] | Arabic 44.5x [22.0, 146.5] | Arabic 2.1x [1.4, 3.6] |
| Persian and Turkish | too few loans | Persian 10.5x [7.6, 14.6] | Persian 4.2x [3.0, 6.0] |
| Arabic and Persian | Arabic 3.1x [2.8, 3.5] | Arabic 3.7x [3.4, 4.2] | Arabic 4.6x [4.1, 5.3] |
| Greek and Latin | Greek 2.2x [1.9, 2.6] | Greek 4.0x [3.2, 5.6] | Greek 17.2x [13.8, 23.4] |

Chinese and Japanese come closest. After 1500, Japanese supplies 4.8% of Chinese loans
(otaku slang, Taiwanese Hokkien *tho͘-má-to͘h* from *tomato*, and Meiji-era coinages
such as 科學技術) and Chinese 6.4% of Japanese ones: even, within a factor of 1.5 either
way, and with explicit loans alone it tips to Japanese 1.5x [1.2, 1.9]. Call it a draw.
With the orthographic borrowings left in, 707 Japanese place and company names push it to
a clean-looking reversal, which is why they are filtered.

English and French close from 24x to 1.6x without crossing: French supplied 75.6% of
Middle English loans and 21.3% of modern English ones, while English's share of French
loans rose from 3.1% to 13.1%. If English overtook French in the twentieth century this
cannot see it, because "after 1500" averages five centuries, and much of English's
borrowing from French came in the first three. Arabic and Spanish close the same way.
Greek and Latin diverge instead: Latin kept borrowing Greek, through New Latin science,
while Greek's need for Latin shrank.

## 5. A check: does it recover English?

![biographies](figures/fig4_biography.png)

Yes. Old English loans are Latin and Old Norse. From 1200 to 1399, French is 78.9% of
English's dated loans; at 1500 it falls to about a fifth, with Latin and Greek taking the
learned share and a long tail of Spanish, Italian, Dutch and German. Spanish shows its
Arabic layer under Old Spanish and the Latin turn after 1500. Ottoman Turkish is Arabic
and Persian, and French arrives with the modern period. The steps fall on stage
boundaries (1150, 1500, 1928) because that is where the dating has information, not
because anything happened in those years.

## 6. Which choices matter

Every threshold here was picked by hand, so `sensitivity.py` reruns the corrected test
sixteen times, changing one choice at a time: where the eras split, how many loans a
language and a pair need, the modern-stage dating rule, spreading each loan over its
window or putting it at the midpoint, where a loan found below an inheritance line goes,
and the orthographic and explicit-only filters.

![sensitivity](figures/fig5_sensitivity.png)

Dutch and English reverses in 15 of the 16 variants, Czech and Polish and Dutch and
German in 13 each, and no other pair in more than two. The failures say more than the
passes:

- **Era boundaries have to sit on stage boundaries.** Moving the late boundary to 1550 is
  the one variant Dutch and English fails. Most modern-stage windows start at 1500, so a
  boundary at 1550 pours about a tenth of every modern loan into the "medieval" era:
  English loans to Dutch there jump from 4 to 111, and the medieval era tips to English
  (6.1% of Dutch loans against Dutch's 2.1% of English's). The number of testable pairs
  doubles to 120 for the same reason. Moving the boundary the other way, to 1450, pushes
  the last half-century of the Middle stages into the modern era, and Dutch and German
  drops out. The data has no information inside a stage, so a boundary in the middle of
  one only mixes stages.
- **Explicit-only keeps just Dutch and English**, for the reason in section 3: the other
  two cannot be tested in the medieval era without the inferred events.
- **A stricter pair floor (40 loans) drops Czech and Polish**, whose medieval exchange is
  37 loans, all of them Czech into Polish.

The pairs that appear once are the ones a looser rule lets in: halving the pair floor to
10 admits German and Italian (20 early German loans into Italian), Greek and
Italian, and English and Persian; lowering the receiver floor to 20 admits Italian and
Occitan; keeping orthographic borrowings admits Chinese and Japanese. The one that may be
real is **Arabic and Persian under midpoint dating**: Persian lent 74 dated loans to
Arabic before 1100 against 6 the other way (9.1x), and after that Arabic dominates (4.2x).
That is the known history, Middle Persian into early Arabic and then the Arabic flood
into New Persian. Even spreading hides it, because Wiktionary's "Persian" covers 800 to
now and a quarter of every Persian loan from Arabic lands before 1100. One variant out of
sixteen makes it a lead, not a finding.

## The hand check

`sample_check.py` draws events by the hash of their language and headword, so the sample
stays put when a rebuild changes the event set elsewhere. Each was judged by reading its
etymology (`tables/check_inferred.csv`, `tables/check_explicit.csv`):

| verdict | 60 inferred | 40 explicit |
|---|---|---|
| right immediate donor | 41 | 39 |
| right ultimate source, an intermediary skipped | 15 | 1 |
| formed in the receiver, not borrowed | 1 | 0 |
| could not tell | 2 | 0 |
| wrong | 1 | 0 |

Explicit events are right 39 times in 40. Inferred events name the language the word came
from 56 times in 60, but a quarter of them name the source of a source: Norwegian
*fabrikkere* credited to Latin rather than German, Dutch *tof* to Hebrew rather than
Yiddish. Thirteen of those 15 skip toward Latin, Greek or Sanskrit. That is a bias with a
direction, and it is why the explicit-only rerun matters: it removes the classical
languages' inflated lead after 1500 (Latin falls from first to third) and leaves the
Dutch and English reversal intact.

An earlier draw found a real bug, now fixed: Rohingya is Indo-Aryan but was missing from
the ancestor table, so its Sanskrit inheritances counted as loans. Fixing that and 39
other Indo-Aryan languages missing for the same reason, along with language names that
carried stray spaces, Malay varieties not recognised as Malay, and 379 donors recorded as
bare codes (`okz` for Old Khmer, the source of 278 loans into Thai),
removed about 480 events.

## What this is not

- **Wiktionary is not a sample of vocabulary.** It is what volunteers wrote, and it is
  uneven: Romanian has a prolific etymologist, Russian does not. Shares remove the
  receiver's coverage from every comparison. They do not remove uneven coverage of donors
  inside one receiver's entries, and nothing here can.
- **These are dictionary entries, not usage.** A loan used once in a botanical treatise
  and *beef* count the same.
- **The dates are intervals, and wide.** Three eras is what the stage labels support, and
  the era boundaries have to sit on the stage boundaries (see section 6). The modern era is
  five centuries long, so nothing here can say when English overtook anything in the
  twentieth century.
- **The stage and ancestor tables are choices.** Anglo-Norman counts as French, all
  Chinese varieties are one lineage, Ottoman Turkish is an earlier stage of Turkish, and
  the dates are conventional periodisations. All of it is in `languages.py`, in one place,
  so it can be disputed line by line. The ancestor table can still miss a language, as the
  hand check showed.
- **Only the first etymology of each headword is read.** Homographs share one headword in
  this table, so a word with two unrelated etymologies contributes only the first.
- **Names in uncased scripts get through** when they are borrowed with an ordinary
  template: *San Marino* in Thai, *United Nations* in Japanese.
- **The inferred events skip intermediaries**, toward the classical languages, as measured
  above.
- **The intervals cover sampling noise, not method.** The bootstrap resamples dictionary
  entries. It says nothing about whether the stage dates or the lineage table are right;
  section 6 is the check on those.

## The data

`https://github.com/droher/etymology-db/releases/download/2023-12/etymology.parquet`,
the December 2023 parse of English Wiktionary. The content is Wiktionary's, under
CC BY-SA 3.0; the parser is Apache 2.0. `data/` is gitignored, and `fetch.py` rebuilds
it.
