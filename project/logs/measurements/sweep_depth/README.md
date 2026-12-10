# The sweep depth CSV: a study guide

What every column of `depth_check`'s CSV means, how the columns relate, and how to
read them. All examples are real rows from the flight
`circuit_room_world_20261209-160347`: circuit_flight in room_world, the 10 × 10 m room
with walls (since 9 Dec 2026), twice round a 2.5 × 1.3 m rectangle, camera at 13 cm.

> Flights from before 9 Dec 2026 were in the old room (14 × 12 m, **no walls**) on a
> 5 × 3 m route: their numbers can't be compared with these. The columns, formulas
> and relations below hold for any flight.

How the data is gathered (the command, the scripts and nodes, the pairing, the
route): [HOW_IT_IS_MEASURED.md](HOW_IT_IS_MEASURED.md).

---

## 1. The idea in one paragraph

Every time the drone's camera takes a picture, two things answer the same question
for every pixel: **how far away is what this pixel sees?**

- **The plane sweep** (`sweep_view`, our code) *estimates* it, from the picture and how
  the drone moved since the previous one. Where it can't tell, it says `NaN`
  ("no answer").
- **Gazebo** *knows* it exactly: a depth camera (`fpv_depth`) sits at the same place as
  the camera, looking the same way. This is the answer key.

`depth_check` puts the two side by side, pixel by pixel, and writes **one row per
picture** with the score. Gazebo is the teacher, the sweep is the student, the CSV is
the marked test.

```
 camera picture ──► sweep_view ──► sweep depth map   (320 x 240, metres or NaN)
                                          │
                                          ├──► depth_check ──► one CSV row
                                          │
 Gazebo depth camera ──────────► true depth map    (640 x 480 → averaged 2x2 → 320 x 240)
```

One picture = 320 × 240 = **76,800 pixels**. Every column of a row summarises those
76,800 comparisons.

---

## 2. The two files

| File | Rows | What it is |
|---|---|---|
| `…160347.csv` | 201, one per picture | The flight frame by frame: *when* was the sweep good or bad |
| `…160347_summary.csv` | 1 | The whole flight at once: **the numbers to report** |

They have the same columns, except that the summary has no `t`. Section 8 explains
how the summary is built; it is **not** the average of the rows.

---

## 3. The foundation: four kinds of pixel

Every column is built from one sorting of the pixels. For each pixel, ask two
questions:

1. **Did the sweep give a distance?** (yes, or `NaN`)
2. **Is something really there?** (does Gazebo have a true distance for it?)

|  | **Something really there** | **Nothing there** (nothing within 50 m) |
|---|---|---|
| **Sweep gave a distance** | **A: compared.** Real answer, error can be measured | **B: false alarm.** The sweep made something up |
| **Sweep said NaN** | **C: missed.** Something there, the sweep didn't see it | **D: quiet.** Nothing there, nothing said: correct |

Frame **t = 13.4** (side 1 of the first lap, looking across the room) sorted this way:

| Box | Pixels | % of image | Column that counts it |
|---|---|---|---|
| A: compared | 16,685 | 21.7% | `compared_px` |
| B: false alarm | 250 | 0.3% | `no_truth_px` |
| C: missed | ≈ 40,400 | ≈ 52.6% | (not stored; see `coverage`) |
| D: quiet | ≈ 19,500 | ≈ 25.4% | (not stored) |

C and D are estimates (section 5 shows how). C counts only things 0.35–8 m away, the
sweep's range; D also holds what is too far or too near for it, where `NaN` is the
right answer.

All the other columns follow from these boxes:

- `answered` = **A + B**, as a share of the image
- `coverage` = **A ÷ (A + C)**, roughly (exact rule in section 4)
- the error columns (`rmse_m`, `mae_m`, `bias_m`, `rel_median`, the bands) look
  **only at box A**, because only there are both a guess and a truth to subtract

> False alarms are rare in this room: **1.5% of all answers** over the flight. The
> walls are in almost every picture, so almost every pixel has a true distance. (In
> the old room without walls, 42% of the answers were about empty space.)

---

## 4. Every column

Each entry gives what the column is, how it is computed, a real example, and how to
read it.

### `t`: when
- **What:** the time the picture was taken, in **seconds of simulated time since
  Gazebo started** (not since takeoff, not wall-clock).
- **Example:** `t = 13.4`, about 13 s into the sim, halfway along the first side.
- **Read it:** it says *when* something happened. Rows are not evenly spaced: the
  depth camera takes 10 pictures/s, but a row is only written when the sweep finished
  one and its Gazebo partner (within 0.01 s) was found, so about 1.9 rows/s.

### `frames`: how many pictures
- **What:** always `1` in a row. In the summary: how many pictures were added together.
- **Example:** summary `frames = 201`: 102 with a sweep, 99 without.

### `answered`: how much of the image got a distance
- **What:** pixels the sweep gave a distance ÷ all pixels.
  ```
  answered = (A + B) / 76,800
  ```
- **Example (t = 13.4):** `0.2205` → (16,685 + 250) / 76,800 = 16,935 / 76,800.
- **Read it:** how much of the picture the sweep *filled in*. **Higher is not better.**
  At t = 8.6, `answered` jumps to 0.555 for one frame, and those answers are worse
  than the frames around it (section 7).

### `coverage`: how much of what's really there it found
- **What:** of the pixels where something really is within the sweep's range
  (Gazebo's distance between `nearest` = 0.35 m and `farthest` = 8 m), the share the
  sweep answered.
  ```
  coverage = pixels answered with something there (0.35–8 m)
             ─────────────────────────────────────────────────
             pixels with something there (0.35–8 m)
  ```
- **Example (t = 13.4):** `0.292`. About 57,100 pixels (74% of the image) had
  something between 0.35 and 8 m. The sweep answered 29% of them and missed the other
  71%.
- **Read it:** "of the things it should see, how many did it see?" False alarms (B)
  are **not** in it. Three traps:
  - It doesn't say whether the answers are *right*. A pixel counts as covered even if
    the distance is wrong. Accuracy is the error columns.
  - It is not a share of `answered`. The two have different totals (see section 5).
  - It is unfair at the far end. It counts things up to 8 m, but the sweep can only
    answer up to **5.13 m** (the last of its 40 guesses is thrown away; see section 9),
    so things at 5–8 m always count as missed. Looking across this room, the far wall
    is 6–8.6 m away: that's much of t = 13.4's 71%.

### `compared_px`: box A
- **What:** pixels with **both** a sweep distance and a true distance. Every error
  column is computed over exactly these pixels.
- **Example (t = 13.4):** `16,685`.
- **Read it:** how much evidence the error numbers in this row rest on. Thousands is
  solid; a few dozen is noise. In this flight every frame with a sweep has at least
  14,000.

### `no_truth_px`: box B, false alarms
- **What:** pixels where the sweep gave a distance but Gazebo has **no** true distance
  (nothing within 50 m; or a 2×2 block where part of it sees nothing).
- **Example (t = 13.4):** `250`. The most in one frame: `2,059` at t = 86.1.
- **Read it:** every one of these is wrong, since the sweep said "there's something at
  X m" about empty space. They are **not in the RMSE** (there's nothing to subtract
  from), so always read this next to `rmse_m`. Here they're small: about 900–1,500 per
  frame facing a wall, 0–750 looking across the room.

### `rmse_m`: the main error number
- **What:** root mean square error, in metres, over box A.
  ```
  error  = sweep distance − true distance        (per pixel)
  rmse_m = √( average of error² )
  ```
- **Example (t = 13.4):** `0.831 m`.
- **Worked by hand:** section 6.
- **Read it:** the "typical" error, with **big mistakes weighted heavily**, because of
  the square. One pixel off by 3 m adds as much as 900 pixels off by 10 cm. This is
  the number the issue asks for.

### `mae_m`: average size of the error
- **What:** mean of |error| over box A.
- **Example (t = 13.4):** `0.517 m`.
- **Read it:** the plain average miss. Always ≤ `rmse_m`. The **gap** between them
  tells how uneven the errors are. Here RMSE is 1.6 × MAE: most pixels are close, a
  few are far off.

### `bias_m`: which way it's wrong
- **What:** mean of error **with its sign** over box A.
- **Example (t = 13.4):** `−0.335 m`.
- **Read it:**
  - **negative:** the sweep says things are **closer** than they are (the cautious
    side, good for collision avoidance)
  - **positive:** it says **farther** (the dangerous side)
  - near 0: errors cancel out. That doesn't mean small errors; check MAE.

  In this flight 87 of the 102 frames with a sweep are negative. Most of the 15
  positive ones are at the start or the end of a side, where the drone speeds up or
  slows down: t = 8.6, 11.3, 23.8, 33.0, 38.8, 39.0, 39.8, 40.1, 45.1, 49.2, 55.6,
  55.8, 92.2, 95.4, 96.6.

### `rel_median`: error in percent of the distance
- **What:** the **median** of |error| ÷ true distance over box A. Half the pixels are
  better than this, half worse.
- **Example (t = 13.4):** `0.0845`: half the pixels are within about 8.5% of their true
  distance.
- **Read it:** fair across distances. 10 cm at 1 m and 50 cm at 5 m are both 10%.
  Being a median, a few wild pixels don't move it. Stored in steps of 0.1%, reported
  as the middle of the step (0.0845 = between 8.4% and 8.5%).

### Bands: `rmse_near_m`, `near_px`, `rmse_mid_m`, `mid_px`, `rmse_far_m`, `far_px`
- **What:** box A split by the **true** distance, with the RMSE of each part:

  | Band | True distance | t = 13.4: RMSE | t = 13.4: pixels |
  |---|---|---|---|
  | near | < 1.5 m | 0.334 m | 2,887 |
  | mid | 1.5 – 4 m | 0.664 m | 9,848 |
  | far | > 4 m | 1.317 m | 3,950 |

- **Read it:** where the error comes from. **Near is what matters for not crashing.**
  Always check the `_px` count before trusting a band's RMSE: a few hundred pixels is
  thin (the smallest in this flight: `far_px = 248` at t = 33.0). A band with 0 pixels
  has RMSE `nan`, as `far` does in every frame facing a near wall: nothing in view is
  beyond 4 m.

---

## 5. How the columns relate

These hold **exactly** in every row of this file (checked):

```
answered × 76,800  =  compared_px + no_truth_px                (A + B)
compared_px        =  near_px + mid_px + far_px                (the bands split A)
rmse_m²            =  (near_px·rmse_near² + mid_px·rmse_mid² + far_px·rmse_far²) / compared_px
```

Check them with t = 13.4:

```
0.2205078 × 76,800            = 16,935  = 16,685 + 250                       ✓
2,887 + 9,848 + 3,950         = 16,685                                       ✓
(2887·0.3345² + 9848·0.6644² + 3950·1.3174²) / 16685 = 0.6908 → √ = 0.831  = rmse_m ✓
```

These are always true:

```
|bias_m|  ≤  mae_m  ≤  rmse_m          (t = 13.4:  0.335 ≤ 0.517 ≤ 0.831)
coverage ≈ compared_px / pixels-with-something-in-0.35–8-m
```

The second one is how section 3 estimated C: 16,685 / 0.292 ≈ 57,100 pixels with
something in range, so about 40,400 of them missed.

### `answered` vs `coverage`: the same pixels, two different totals

Both are built on box A, divided by a different total. For t = 13.4:

```
answered = 22%  =   A 21.7%  +  B 0.3% (false alarms)
coverage = 29%  =   A 21.7%  ÷  (A 21.7% + C 52.6% missed)  =  21.7 / 74.3
```

| Question | Total it's measured against | t = 13.4 |
|---|---|---|
| How much of the image got a distance? (`answered`) | the whole image | 22% |
| Of the sweep's answers, how many point at something real? (not a column: A ÷ (A+B)) | the sweep's answers (22%) | 98.5% |
| Of the real things, how many did it answer? (`coverage`) | what's really there (74%) | 29% |

### Rows with no sweep

When the drone takes off, turns, hovers or lands, the sweep doesn't run (it needs the
camera to move forward or sideways between pictures). The row then has
`answered = 0`, `coverage = 0`, `compared_px = 0`, and every error column is `nan`.
99 of the 201 rows are like this. They are not errors; they mean "nothing to mark".

---

## 6. Calculating the errors by hand

Every error number comes from the same short list: for each compared pixel (box A),
the sweep's distance and the true one. This section takes **5 made-up pixels** and
calculates every error number step by step, the way `compare()` in
`drone_colision/depth_error.py` does for the 76,800 pixels of a picture.

### The 5 pixels

| Pixel | True distance | Sweep says |
|---|---|---|
| 1 | 1.20 m | 1.10 m |
| 2 | 2.00 m | 1.80 m |
| 3 | 2.50 m | 2.60 m |
| 4 | 3.00 m | 2.70 m |
| 5 | 5.00 m | 3.77 m |

Pixel 5 is the guess-spacing problem from section 9. Nothing lies between the guesses
3.77 and 5.13 m, so a thing at 5.00 m that is read as 3.77 is the sweep doing its best.

### Step 1: the error of each pixel, and what is made from it

`error = sweep − true`. Negative means the sweep says "closer".

| Pixel | True | Sweep | error | error² | \|error\| | \|error\| ÷ true |
|---|---|---|---|---|---|---|
| 1 | 1.20 | 1.10 | −0.10 | 0.0100 | 0.10 | 0.083 (8.3%) |
| 2 | 2.00 | 1.80 | −0.20 | 0.0400 | 0.20 | 0.100 (10.0%) |
| 3 | 2.50 | 2.60 | +0.10 | 0.0100 | 0.10 | 0.040 (4.0%) |
| 4 | 3.00 | 2.70 | −0.30 | 0.0900 | 0.30 | 0.100 (10.0%) |
| 5 | 5.00 | 3.77 | −1.23 | 1.5129 | 1.23 | 0.246 (24.6%) |
| **Sum** | | | **−1.73** | **1.6629** | **1.93** | **0.569** |

Every number below is one of these sums divided by 5 (the pixel count), or a median
of a column.

### Step 2: RMSE (`rmse_m`)

```
mean of error²   = 1.6629 / 5 = 0.3326
RMSE             = √0.3326    = 0.577 m
```

Square, average, square root. Because of the square, pixel 5 alone contributes
1.5129 of the 1.6629: **91% of the RMSE comes from one pixel out of five.**

### Step 3: MAE (`mae_m`)

```
MAE = 1.93 / 5 = 0.386 m
```

The plain average size of the miss. RMSE (0.577) is bigger than MAE (0.386): there's
one big miss among small ones.

### Step 4: bias (`bias_m`)

```
bias = −1.73 / 5 = −0.346 m
```

The signed average: negative, so the sweep reads things closer than they are. Here
that's mostly pixel 5's doing; pixel 3's +0.10 cancels part of the rest.

### Step 5: AbsRel (not in the CSV)

```
AbsRel = 0.569 / 5 = 0.114   (11.4%)
```

The **average** of |error| ÷ true, the standard number in depth estimation papers.
`depth_check` does **not** write it. It's here so you know what it is and can compare
with published work.

### Step 6: median relative error (`rel_median`)

Sort the last column and take the middle one:

```
4.0%   8.3%   [10.0%]   10.0%   24.6%
                  ↑ the 3rd of 5
rel_median = 0.100   (10.0%)
```

Half the pixels are better than 10%, half worse. Pixel 5's 24.6% is just "the worst
one": the median doesn't care *how* bad it is.

> `depth_error.py` doesn't keep the list of all relative errors (that would be
> millions of numbers per flight). It counts how many pixels fall in each 0.1% step
> (0–0.1%, 0.1–0.2%, …) and returns the middle of the step where the middle pixel
> lands. So the CSV gives the median to within 0.1%: here 0.0995 or 0.1005 instead
> of exactly 0.100.

### Step 7: the bands (`rmse_near_m`, `rmse_mid_m`, `rmse_far_m`)

Split the pixels by **true** distance and do step 2 inside each group:

| Band | Pixels | Sum of error² | RMSE | `_px` |
|---|---|---|---|---|
| near (< 1.5 m) | 1 | 0.0100 | √(0.0100 / 1) = 0.100 m | 1 |
| mid (1.5–4 m) | 2, 3, 4 | 0.1400 | √(0.1400 / 3) = 0.216 m | 3 |
| far (> 4 m) | 5 | 1.5129 | √(1.5129 / 1) = 1.230 m | 1 |

The bands add back up to the whole (section 5):
`(1·0.100² + 3·0.216² + 1·1.230²) / 5 = 0.3326 → √ = 0.577` ✓

### Step 8: what one bad pixel does to each number

The same pixels **without pixel 5**:

| | With pixel 5 | Without | Change |
|---|---|---|---|
| RMSE | 0.577 m | 0.194 m | ÷ 3 |
| MAE | 0.386 m | 0.175 m | ÷ 2.2 |
| bias | −0.346 m | −0.125 m | ÷ 2.8 |
| AbsRel | 11.4% | 8.1% | −3.3 points |
| median relative | 10.0% | 9.2% | almost the same |

This is why the CSV has several error numbers:
- **RMSE** reacts most to big misses. It's the one to watch for "is anything badly
  wrong?"
- **MAE** is the typical miss.
- **The median** shows the typical pixel and ignores the worst ones.
- **AbsRel** sits in between: an average, so the bad pixel counts, but as a share of
  its distance, so a far pixel's error weighs less than in RMSE.

### The same thing in the code

`compare()` in `depth_error.py` doesn't average right away. It keeps **sums**, so that
pictures (and the whole flight) can be added together exactly:

| Kept in `Sums` | In this example | Becomes |
|---|---|---|
| `compared` | 5 | the divisor |
| `sq` | 1.6629 | RMSE = √(sq / compared) |
| `abs_err` | 1.93 | MAE = abs_err / compared |
| `err` | −1.73 | bias = err / compared |
| `rel` (0.1% steps) | one count each in steps 40, 83, 99/100, 99/100, 246 | the median |
| `band_n`, `band_sq` | near 1 / 0.0100, mid 3 / 0.1400, far 1 / 1.5129 | the band RMSEs |

For the summary file, the sums of every picture are added first and the division
happens once at the end. That's why the summary's RMSE isn't the average of the
rows' RMSE (section 8).

---

## 7. Five real frames, read in full

### t = 2.1: no sweep
```
answered 0  coverage 0  compared_px 0  no_truth_px 0  rmse nan …
```
The drone is taking off. No sweep ran, so there's nothing to compare. The row only
shows that a picture existed.

### t = 8.6: it filled more of the picture, and got worse
```
answered 0.555  coverage 0.786  compared_px 42,417  no_truth_px 189
rmse 1.142  mae 0.648  bias +0.238  rel_median 0.1315
near 0.761 m (18,685 px)   mid 1.257 m (19,258 px)   far 1.770 m (4,474 px)
```
- The second frame of the flight with a sweep. The frames just before and after
  answer about 20–24% of the picture; this one answers 56%.
- **Bias is positive**: the sweep says things are *farther* than they are, the
  dangerous direction. And `near` is off by 0.76 m over 18,685 pixels: things close
  to the drone, read wrong.
- **Lesson: high `answered` and high `coverage` are not accuracy.** The extra answers
  came with bigger errors. Read the error columns.

### t = 16.5: the far wall, out of reach
```
answered 0.193  coverage 0.251  compared_px 14,081  no_truth_px 738
rmse 2.055  mae 1.534  bias −1.054  rel_median 0.4775
near 0.566 m (3,771 px)   mid 1.279 m (6,216 px)   far 3.428 m (4,094 px)
```
- The end of side 1 of the first lap, looking along +x at a wall 6.1 m away.
- The sweep can't answer beyond 5.13 m (section 9), so the wall gets called much too
  close: `far` RMSE 3.4 m, `bias −1.05`, half the pixels off by more than 47%.
- It's also the last frame before the turn, where the drone slows down.

### t = 48.8: the best frame, facing a near wall
```
answered 0.947  coverage 0.946  compared_px 71,416  no_truth_px 1,331
rmse 0.127  mae 0.043  bias −0.003  rel_median 0.0225
near 0.088 m (50,962 px)   mid 0.194 m (20,454 px)   far nan (0 px)
```
- Side 4 of the first lap, the +y wall about 1.5 m ahead.
- 95% of the picture got a distance and almost all of it is right: half the pixels
  within 2.3%, near things (two-thirds of the picture) read to **9 cm**, no lean
  either way.
- `far` is `nan`: nothing in view is beyond 4 m.
- This is what collision avoidance needs, and the sweep delivers it **when the
  obstacle is within a few metres**.

### t = 49.2: 0.4 s later, the end of the side
```
answered 0.972  coverage 0.971  compared_px 73,086  no_truth_px 1,545
rmse 0.475  mae 0.242  bias +0.124  rel_median 0.1095
near 0.210 m (54,479 px)   mid 0.870 m (18,607 px)   far nan (0 px)
```
- The last frame of the same side, as the drone stops before the turn. RMSE goes from
  0.13 to 0.48 m and the bias turns positive.
- The same happens at the end of side 3 (t = 39.8, 40.1) and side 8 (t = 96.6). The
  likely reason: as the drone slows, the pictures it compares were taken closer
  together, and a short baseline measures distance worse. Not checked yet.

---

## 8. The summary file

```
frames 201  answered 0.2326  coverage 0.303  compared_px 3,536,194  no_truth_px 53,736
rmse 0.672  mae 0.364  bias −0.177  rel_median 0.1015
near 0.345 m (1,106,659 px)   mid 0.555 m (2,209,881 px)   far 1.892 m (219,654 px)
```

### How it's built

The summary is **not the average of the rows**. It pours every compared pixel of
every frame into one pot and computes each metric once over the pot. Frames with more
pixels weigh more; frames with no sweep add nothing to the errors.

| Column | How it relates to the rows (checked) |
|---|---|
| `frames` | number of rows (201) |
| `compared_px`, `no_truth_px`, `near/mid/far_px` | **sum** of the column |
| `answered` | mean of the column (every frame has the same pixel count) |
| `rmse_m` | √( Σ rmse² × compared_px / Σ compared_px ) = 0.672. The plain mean of the rows' RMSE is 0.722, which is the wrong way to combine them |
| `mae_m`, `bias_m` | mean of the rows weighted by `compared_px` |
| `coverage` | over all pixels with something there; **can't** be rebuilt from the rows (the row doesn't store that count). The mean of the rows is 0.275; the summary is 0.303 |
| `rel_median` | the median over *every* pixel's relative error; **can't** be rebuilt from the rows' medians |

### What it says

- **RMSE 0.67 m, MAE 0.36 m.** A typical answer is off by about a third of a metre,
  with some big misses.
- **Bias −0.18 m.** It leans toward "closer than real".
- **Half the answers within 10.2%** of the true distance.
- **Near 0.35 m / mid 0.56 m / far 1.89 m.** Error grows with distance. The far band
  is only 6% of the compared pixels but **49% of the squared error**: most of the
  RMSE comes from things beyond 4 m.
- **Coverage 30% over the flight**, but that counts the 99 frames with no sweep as 0.
  On frames with a sweep only, it averages 54%.
- **53,736 false alarms vs 3,536,194 compared**: 1.5% of the sweep's answers were
  about empty space.

### Two kinds of side

The 8 sides split cleanly by what's in front of the camera:

| | Facing a near wall (sides 3, 4, 7, 8) | Facing across the room (sides 1, 2, 5, 6) |
|---|---|---|
| Wall ahead | 1.4 – 3.9 m | 6.1 – 8.6 m |
| Rows with a sweep | 46 | 56 |
| RMSE | **0.38 m** | **1.07 m** |
| MAE | 0.24 m | 0.65 m |
| bias | −0.08 m | −0.39 m |
| coverage (mean of rows) | 76% | 36% |
| near / mid / far RMSE | 0.28 / 0.42 / 0.93 m | 0.51 / 0.80 / 1.95 m |
| far pixels | 16,272 | 203,382 |

Same sweep, same flight: **within about 4 m it's good, beyond 5 m it can't answer
right** (section 9). The flight's single number (0.67 m) mixes the two, so report
them separately too.

---

## 9. Why the far errors are big: the 40 guesses

The sweep doesn't measure distance directly. It tries **40 fixed distances**
(`nearest` 0.35, `farthest` 8.0, `steps` 40 in `sweep.yaml`), spread evenly in
1/distance, and keeps the one that fits best:

```
0.35 0.36 0.37 0.38 0.39 0.40 0.41 0.42 0.44 0.45 0.46 0.48 0.50 0.51
0.53 0.55 0.58 0.60 0.63 0.66 0.69 0.72 0.76 0.80 0.85 0.90 0.97 1.04
1.12 1.21 1.32 1.46 1.62 1.83 2.10 2.47 2.98 3.77 5.13 8.00
```

- The first and last are thrown away (a best fit at the end usually means "beyond the
  end"), so real answers are **0.36 to 5.13 m**.
- They're 1 cm apart up close and **1.4 m apart between 3.77 and 5.13**. A thing at
  4.4 m can only be called 3.77 or 5.13. That alone is about 0.6 m of error, and it
  explains much of `rmse_far` and the negative bias (things at 6–7 m are called 5.13).
- Plain areas filled by the blank-surface step can land between the guesses.
- In this flight, looking along +x (sides 1 and 5) the wall is 6.1–8.6 m away, and
  looking along −y (sides 2 and 6) 7.3–8.6 m: all beyond 5.13 m. Those walls can only
  be called 5.13 m or closer. That's the far band's 1.9 m RMSE and most of the
  negative bias.

---

## 10. The flight as a timeline

The rows' times line up with circuit_flight's route: takeoff, then twice round
(2.5 m, turn right, 1.3 m, turn right, 2.5 m, turn right, 1.3 m, turn right), then
land. Each straight side gives a stretch of rows with a sweep; each turn, a stretch
without.

| t (s) | What the drone does | Rows | Sweep | RMSE (m) | Coverage | Notes |
|---|---|---|---|---|---|---|
| 0.9 – 7.1 | takeoff | 15 | no | none | none | |
| 8.4 – 16.5 | **side 1**, +x, 2.5 m | 16 | yes | 0.63 – 2.06 | 25 – 79% | wall 8.6 → 6.1 m: out of reach |
| 17.0 – 20.1 | turn | 8 | no | none | none | |
| 21.8 – 25.2 | **side 2**, −y, 1.3 m | 10 | yes | 0.68 – 1.39 | 32 – 59% | wall 8.6 → 7.3 m |
| 26.3 – 30.5 | turn | 9 | no | none | none | |
| 31.0 – 40.1 | **side 3**, −x, 2.5 m | 16 | yes | 0.15 – 1.06 | 32 – 96% | wall 3.9 → 1.4 m: gets better as it nears |
| 41.0 – 44.7 | turn | 9 | no | none | none | |
| 45.1 – 49.2 | **side 4**, +y, 1.3 m | 10 | yes | 0.13 – 0.50 | 84 – 97% | wall 2.7 → 1.4 m: the best stretch |
| 50.1 – 53.9 | turn | 8 | no | none | none | |
| 55.4 – 62.2 | **side 5** (lap 2, side 1) | 19 | yes | 0.66 – 1.41 | 28 – 49% | |
| 63.8 – 68.1 | turn | 5 | no | none | none | |
| 68.7 – 72.7 | **side 6** (lap 2, side 2) | 11 | yes | 0.75 – 2.30 | 31 – 49% | the worst stretch (1.37 m over all its pixels) |
| 73.3 – 77.7 | turn | 11 | no | none | none | |
| 78.5 – 86.1 | **side 7** (lap 2, side 3) | 13 | yes | 0.23 – 0.88 | 42 – 96% | |
| 87.7 – 91.1 | turn | 9 | no | none | none | |
| 91.9 – 96.6 | **side 8** (lap 2, side 4) | 7 | yes | 0.11 – 0.66 | 79 – 97% | best single frame: t = 94.8, 0.114 m |
| 97.3 – 109.2 | last turn, land | 25 | no | none | none | |

The second lap repeats the first, but not exactly. Over all its pixels, side 2 gives
1.02 m in lap 1 and 1.37 m in lap 2; the other sides agree within 0.07 m. That's how
much one flight's figures can wander on their own.

---

## 11. What the CSV does *not* tell you

- **Whether a covered pixel is right.** That's the error columns.
- **How many pixels had something there.** Not stored. It can only be estimated from
  `compared_px / coverage` (see section 5).
- **The share of answers that are real** (A ÷ (A+B)). Not a column; compute it as
  `compared_px / (compared_px + no_truth_px)`.
- **Where the false alarms are.** Facing a wall there are still about 900–1,500 per
  frame, steady whatever the distance. Why isn't known yet; one depth picture would
  show it.
- **Edges of objects.** The true map is averaged 2×2 to match the sweep's size. A
  block across an edge gets an in-between distance, which adds a little error at
  edges.
- **The real drone.** Gazebo's picture is clean (no noise, perfect lens). The
  odometry is already the estimator's, from simulated flow, like on the real drone.
  Expect the real camera to do worse.

---

## 12. Quick reference

| Column | One line | Good is | Watch out |
|---|---|---|---|
| `t` | sim time of the picture, s | none | not since takeoff |
| `frames` | pictures in this row / summary | none | includes frames with no sweep |
| `answered` | share of the image that got a distance | — | includes false alarms |
| `coverage` | share of real things (0.35–8 m) that got a distance | high | not accuracy; unfair past 5.13 m |
| `compared_px` | pixels with guess and truth | many | the error columns' sample size |
| `no_truth_px` | distances given to empty space | low | not in the RMSE |
| `rmse_m` | typical error, big misses weighted | low | read with `no_truth_px` |
| `mae_m` | average error size | low | gap to RMSE = uneven errors |
| `bias_m` | average signed error | near 0 or slightly negative | positive = says "farther" (dangerous) |
| `rel_median` | median error as % of distance | low | robust to wild pixels |
| `rmse_<band>_m` | RMSE for true < 1.5 / 1.5–4 / > 4 m | low, **near** most | check `<band>_px` first |
| `<band>_px` | pixels in the band | many | < a few hundred = noise |

---

## 13. What to do with it

1. **Fly it again, twice** (`make sim-circuit`). The flow noise is different every run
   (`seed: -1`), so three flights show how much the numbers move by themselves. The
   issue asks for three runs: two to tune `sweep.yaml`, one to check the result.
2. **Check each new summary:** about 200 frames, `compared_px` in the millions, and 8
   stretches of rows with a sweep (one per side). Fewer stretches = the flight stopped
   early.
3. **File it** in the team's measurement layout (`measurements/sweep_depth/<date>_<commit>/`
   plus a line in `history.csv`, see `project/logs/README.md`) and commit it, so later
   changes to `sweep.yaml` can be compared.
4. **Report** RMSE (near/mid/far), bias, median error, coverage and false alarms
   together, for the whole flight **and** split into wall-facing and across-the-room
   sides (section 8). Give the conditions: room_world (10 × 10 m with walls, since
   9 Dec 2026), the route (2.5 × 1.3 m, 2 laps), camera 13 cm / 1.5 cm / 20° up, the
   Wi-Fi link model on, one flight, sweeps only on the straight sides.
