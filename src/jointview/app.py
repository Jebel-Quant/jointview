"""The marimo notebook itself: two pickers, one chart, a summary table either side.

Run it with the ``jointview`` command rather than opening this file — see
:mod:`jointview.cli`, which starts marimo on this notebook and passes it ``--data``,
``--height`` and ``--rf``.
"""

# The cell signatures below are marimo's, not ours: it names every cell ``_``, derives
# the parameters from what the cell reads, and rewrites both on save. Annotating them
# would be annotating generated code that the next edit in the marimo editor throws
# away — and the types are marimo's UI plumbing, so the annotations would be `Any`
# anyway. Told to ruff here rather than in a config file, so the reason sits next to
# the code it excuses. (ty asks for none of this; it does not require annotations.)
#
# N803 is there for the same reason. A cell's parameters *are* the names it reads, so a
# cell reading a module-level constant — `WINDOWS`, `WINDOW_ALL` — takes an upper-case
# argument. That is marimo spelling a constant's own name back, not an argument named
# against the convention here, and lower-casing it would mean aliasing the constant to
# hide the shape of the generated code.
# ruff: noqa: ANN001, ANN202, N803
#
# The `return` closing each cell is marimo's too, and it is why four of them below carry
# a `# pragma: no cover`. Running the notebook never calls these functions: marimo keeps
# each cell as its body alone — the stored source parses to Import, Expr, Assign or
# FunctionDef, never Return — and executes that as two code objects, the body exec'd and
# a final expression eval'd to become the cell's output. So no `return` here is ever
# reached, by `app.run()` or by anything else.
#
# Which makes the interesting case the five that carry no pragma. They are not better
# tested; they are shadowed. Where a cell ends in a statement rather than an expression,
# marimo emits its synthetic end-of-cell expression onto the next line down, and for a
# one-line last statement that line is the `return`. Coverage sees bytecode there and
# marks it hit. Nothing to fix — but the four pragmas are the honest cells, not the
# neglected ones, and removing them would report a reach that `tests/test_app.py` does
# not have.

import marimo

__generated_with = "0.23.15"
app = marimo.App(width="full")


@app.cell
def _():
    """Import marimo — the one cell every other cell here depends on."""
    import marimo as mo

    return (mo,)  # pragma: no cover


@app.cell
def _(mo) -> None:
    """Give the plot back the margins marimo reserves for prose."""
    # marimo pads a notebook for prose — 96px of side margin and 48px under the last
    # cell, twice over. This is a single-screen instrument, so those margins go back to
    # the plot. First cell so the trim is in the DOM before anything that sizes itself
    # against the page — the chart follows its container's width — is laid out.
    #
    # Matched on class *substrings* because the classes are Tailwind and carry colons;
    # if a future marimo renames them the rules stop applying and the app still lays
    # out, only roomier.
    mo.Html("""
    <style>
      #App [class*="xl:px-24"] { padding-inline: 0.75rem !important; }
      #App [class*="pb-24"] { padding-bottom: 0 !important; }
      #App .output-area { padding-inline: 0 !important; }
      /* vega-embed keeps a further 38px on the right for its own "..." menu. That one
         is out of reach — marimo renders the chart into a shadow root — and it buys
         the save/view-source menu, so it stays. */
    </style>
    """)
    return  # pragma: no cover


@app.cell
def _(mo):
    """Load the frame, and settle the three things the command line gets a say in."""
    from jointview.columns import (
        WINDOW_ALL,
        WINDOWS,
        aligned,
        date_column,
        default_pair,
        series_columns,
        windowed,
    )
    from jointview.data import load_frame
    from jointview.plot import drawn_points, line_chart
    from jointview.stats import summary_markdown

    # jointview navs.parquet --height 900
    frame = load_frame(mo.cli_args().get("data"))
    names = series_columns(frame)
    # Nothing on the page has a height for the plot to follow, so it is a number. 700
    # fills a laptop window once the notebook margins are gone; a tall monitor wants
    # more, and only the person looking at it knows which they have.
    plot_height = int(mo.cli_args().get("height") or 700)
    # The risk-free rate subtracted from each period's return before the statistics are
    # computed, as a decimal fraction (0.02 is 2%) so it matches --rf and stats. The
    # control below opens on it and the tables name the rate they actually use.
    rf_default = float(mo.cli_args().get("rf") or 0.0)
    return (
        WINDOWS,
        WINDOW_ALL,
        aligned,
        date_column,
        default_pair,
        drawn_points,
        frame,
        line_chart,
        names,
        plot_height,
        rf_default,
        summary_markdown,
        windowed,
    )


@app.cell
def _(default_pair, frame, mo, names):
    """Build the two series pickers, opened on a pair worth looking at."""
    a_start, b_start = default_pair(frame)

    # One dropdown is the whole selector: it holds its own value, so there is no
    # mo.state and no two-way binding to keep in step. It also costs a fixed two lines
    # of the panel whatever the frame is — a radio list grew with the column count,
    # and a wide parquet would have turned the side panels into a scroll.
    def _pick(start):
        """One dropdown over every series, opened on the column at ``start``."""
        return mo.ui.dropdown(
            options=names,
            value=names[start],
            # Searchable from ten columns up, where scanning the list stops being
            # quicker than typing. Below that the search box is only in the way.
            searchable=len(names) >= 10,
            # There is no such thing as a plot of no series: the "--" entry would only
            # ever be a way to break the chart.
            allow_select_none=False,
            full_width=True,
        )

    a_pick, b_pick = _pick(a_start), _pick(b_start)
    return a_pick, b_pick


@app.cell
def _(WINDOWS, WINDOW_ALL, date_column, frame, mo, rf_default):
    """The controls over the plot: the sample window, the risk-free rate, and indexing."""
    # Two NAVs on one axis only mean something on a shared scale; off, the raw levels
    # are there for a pair that already shares one.
    rebase = mo.ui.switch(value=True, label="index both to 100")

    # A decimal fraction rather than a percentage, matching --rf and stats.rf. Bounds
    # are a full -100% to +100% per period, so negative rates fit and no realistic
    # rate is refused; the step is ten basis points (0.001), fine enough to nudge a
    # rate and coarse enough to type over. Opens on the command line's value, zero
    # unless --rf was given.
    rf = mo.ui.number(
        start=-1.0,
        stop=1.0,
        step=0.001,
        value=rf_default,
        label="risk-free rate (decimal, 0.02 = 2%)",
    )

    # A radio rather than a date-range picker, and one row rather than two boxes: the
    # questions actually asked of a NAV curve are "this year" and "the last three years",
    # and a chip answers them in a click. Exclusive by construction, which is what the
    # sample being one stretch of calendar requires — the whole of it by default, because
    # a file's own span is the only window nobody has to have chosen.
    #
    # Cut by date, so a frame numbered by row has nothing to cut against and is offered
    # the whole sample alone. Three chips that quietly did nothing would be worse than
    # their absence.
    windows = list(WINDOWS) if date_column(frame) else [WINDOW_ALL]
    window = mo.ui.radio(options=windows, value=WINDOW_ALL, inline=True)
    return rebase, rf, window


@app.cell
def _(a_pick, aligned, b_pick, frame, line_chart, plot_height, rebase, window, windowed):
    """Read the controls, and derive everything the layout below draws."""
    a_column = a_pick.value
    b_column = b_pick.value
    # The window is taken once, here, and both the chart and the tables are built from
    # what it leaves — which is what keeps the caption's promise under a cut. Rebasing
    # follows it too: 100 lands at the start of the window, which is the comparison
    # choosing a window asks for.
    shown = windowed(frame, window.value)
    pair = aligned(shown, a_column, b_column)
    chart = line_chart(shown, a_column, b_column, rebase=rebase.value, height=plot_height)
    return a_column, b_column, chart, pair


@app.cell
def _(WINDOW_ALL, drawn_points, mo, summary_markdown):
    """The furniture the page is assembled from: the panel pieces, and the caption."""

    def summary_table(pair, side, title, rf=0.0):
        """A metric table for one side of ``pair``, or a note when the sample is too short.

        The whole aligned frame goes in rather than the column alone: jQuantStats reads
        the annualisation factor off the spacing of the period column, so the dates have
        to travel with the levels. ``rf`` travels on too: the ratio rows name the rate
        they are quoted against.
        """
        try:
            return mo.md(summary_markdown(pair, side, title=title, rf=rf))
        except (ValueError, KeyError):
            return mo.md(f"**{title}** — too few overlapping observations to summarise.")

    # A dropdown and seventeen metrics: the panel is now the same height whatever the
    # frame holds, so it no longer needs the scroll box that a per-column radio list
    # did. The wide gap keeps the split legible — the dropdown is a control, the
    # table under it is a result, and they should not read as one column of text.
    def panel(label, picker, table):
        """One side of the page: a heading, its picker, and the table underneath."""
        return mo.vstack(
            [
                mo.md(f"**{label}**"),
                mo.vstack([picker, table], gap=1.75),
            ],
            gap=0.5,
        )

    def caption(a_column, b_column, frame, pair, window=WINDOW_ALL):
        """One line under the plot saying what it is of, and what the tables describe.

        Two numbers, and past `plot.MAX_POINTS` they differ: the curve is thinned for the
        browser's sake while the tables go on describing every date in the common sample.
        Saying so is what keeps this a caption rather than a claim — a max drawdown in a
        table can sit at a date the line no longer carries a point for.

        The window is named for the same reason. `frame` is the whole file whatever is
        selected, so under a cut the dates missing from the sample were not dates a series
        was absent on — they were dates left outside the window, and "252 of 1,500 dates
        where both series are present" would report a choice as a hole in the data.
        """
        dropped = frame.height - pair.height
        note = f" of {frame.height:,}" if dropped else ""
        inside = "" if window == WINDOW_ALL else f" inside `{window}`"
        sample = f"{pair.height:,}{note} dates{inside} where both series are present"
        drawn = drawn_points(pair.height)
        body = (
            f"{drawn:,} points drawn from {sample}; the tables summarise all {pair.height:,}"
            if drawn < pair.height
            else f"{sample}, which is also what the tables summarise"
        )
        # The multiplication sign is the character this means; a lowercase x beside two
        # column names reads as part of one of them.
        return mo.md(f"`{a_column}` × `{b_column}` — {body}.")  # noqa: RUF001

    return caption, panel, summary_table  # pragma: no cover


@app.cell
def _(a_column, b_column, caption, chart, frame, mo, pair, rebase, rf, window):
    """The middle column: the controls, the chart, and a line saying what it is of."""
    # The controls share one row above the plot: the windows under the y-axis on the
    # left, and the risk-free rate beside the index switch over the end of the lines on
    # the right. All are about how the picture and its tables are read rather than about
    # either series, and none is wide enough to spend a line of the page on. Pushed to
    # the two ends of that row, which is the chart's own width, so the row reads as the
    # plot's own frame rather than as a caption above it. Nothing sits outside those
    # limits: the hstack is the chart's container, so "space-between" can only reach the
    # edges the picture already occupies.
    right = mo.hstack([rf, rebase], justify="end", align="center", gap=1.0)
    controls = mo.hstack([window, right], justify="space-between", align="center", gap=1.5)
    # No align= here: centring would shrink the stack to its content and hand the chart
    # back the gutter that "container" is there to fill.
    figure = mo.vstack(
        [controls, chart, caption(a_column, b_column, frame, pair, window.value)],
        gap=0.25,
    )
    return (figure,)


@app.cell
def _(a_column, a_pick, b_column, b_pick, figure, mo, pair, panel, rf, summary_table) -> None:
    """Lay out the page: a picker and its table either side of the figure."""
    mo.hstack(
        [
            panel("left", a_pick, summary_table(pair, "a", a_column, rf=rf.value)),
            figure,
            panel("right", b_pick, summary_table(pair, "b", b_column, rf=rf.value)),
        ],
        # The side panels hold a dropdown and a two-column table; anything wider than
        # that is width taken off the picture.
        widths=[1, 6, 1],
        align="start",
        gap=0.75,
    )
    return  # pragma: no cover


if __name__ == "__main__":
    app.run()
