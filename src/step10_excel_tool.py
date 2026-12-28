"""Step 10. Build the Excel supplier check. All calculated cells are live formulas."""

from datetime import date

import pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.properties import PageSetupProperties

from config import BERRY, HONEY, INK, NAVY, OCEAN, OUTPUTS, ROOT, YEARS_BETWEEN
from scoring import (
    CAPITAL_LIMITS,
    CAPITAL_ORDER,
    CAPITAL_POINTS,
    FILING_ORDER,
    FILING_POINTS,
    HIGH_FROM,
    MEDIUM_FROM,
    MOST_POINTS,
    NEVER,
    ONE_LATE,
    SILENT,
    TOO_NEW,
    TWO_LATE,
    UP_TO_DATE,
    YOUNG_POINTS,
    YOUNG_YEARS,
)

FONT = "Arial"
FIRST, ROWS = 13, 300  # rows for suppliers
LAST = FIRST + ROWS - 1
CHECK, CARD, WORTH = "'Supplier check'", "'Score card'", "'Is a check worth it'"
CARD_LAST = 5 + MOST_POINTS  # last row with points on the score card
WORTH_LAST = 11 + MOST_POINTS

thin = Side(style="thin", color="D3DBE0")
line = Border(bottom=thin)


def fill(colour):
    return PatternFill("solid", start_color=colour.lstrip("#"))


INPUT, HEAD, SOFT = fill("#FFF4D9"), fill(NAVY), fill("#EDF3F7")


def write(ws, cell, value, bold=False, size=10, colour=INK, style=None, centre=False):
    c = ws[cell]
    c.value = value
    c.font = Font(name=FONT, bold=bold, size=size, color=colour.lstrip("#"))
    c.alignment = Alignment(vertical="center", horizontal="center" if centre else None)
    if style:
        c.number_format = style
    return c


def entry(ws, cell, value, style="General"):
    """A cell the user may change."""
    c = write(ws, cell, value, bold=True, colour="#0000FF", style=style, centre=True)
    c.fill, c.border = INPUT, Border(thin, thin, thin, thin)


def result(ws, cell, formula, style="General"):
    write(ws, cell, formula, bold=True, style=style, centre=True).fill = SOFT


def header(ws, row, names, height=34, first_column=1):
    for k, name in enumerate(names, start=first_column):
        c = write(ws, f"{get_column_letter(k)}{row}", name, bold=True, colour="#FFFFFF")
        c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[row].height = height


def layout(ws, title, subtitle, sizes):
    ws.sheet_view.showGridLines = False
    for k, width in enumerate(sizes, start=1):
        ws.column_dimensions[get_column_letter(k)].width = width
    write(ws, "A1", title, bold=True, size=16, colour=NAVY)
    write(ws, "A2", subtitle)
    ws.row_dimensions[1].height = 26


def start_sheet(ws, bands):
    title = "Three facts from the public company register, one score, one next step."
    layout(ws, "Supplier check", title, [34, 104])
    high, low = bands.loc["High", "closure_rate"], bands.loc["Low", "closure_rate"]
    steps = {
        "1. Look the supplier up": "Open the company master data of the Ministry of Corporate Affairs (mca.gov.in).",
        "2. Copy three facts": "Date of incorporation, date of the newest balance sheet, paid up capital.",
        "3. Fill in the yellow cells": "One row per supplier on the sheet Supplier check. The rows in the file are invented.",
        "4. Start at the top": "Column A shows the order. Suppliers marked Ask have no recent accounts.",
        "5. Set your own costs": "The sheet Is a check worth it holds the cost of a check and the money at risk.",
    }
    notes = {
        "What was measured": "1,162,811 Indian companies, scored with facts from January 2020 and followed to October 2026.",
        "Closed": "Struck off the register or in the process. It does not mean fraud or unpaid bills.",
        "High risk": f"{high:.0%} closed within 6.7 years, so most did not. Ask first, do not reject.",
        "Low risk": f"{low:.0%} closed. The score does not see insolvency, late deliveries or bad quality.",
        "Companies under 2 years": "There is little history to read. Ask for a bank reference and keep the first advance small.",
        "No recent accounts": "Suppliers that never filed, or not for three years, are marked Ask. Their closure rate jumps "
        "from year to year, so the risk is unknown.",
        "Accounts date": "Accounts to 31 March count as due from 1 December of the same year.",
        "Other firms": "Proprietorships, partnerships and LLPs are not covered.",
    }
    row = 4
    blocks = (("How to use it", steps), ("What the score says and what it does not say", notes))
    for title, lines in blocks:
        write(ws, f"A{row}", title, bold=True, size=12, colour=NAVY)
        for row, (name, text) in enumerate(lines.items(), start=row + 1):
            write(ws, f"A{row}", name, bold=True)
            write(ws, f"B{row}", text)
            ws.row_dimensions[row].height = 19
        row += 2
    write(ws, f"A{row}", "Yellow cell").fill = INPUT
    write(ws, f"B{row}", "You fill it in or change it. Everything else is calculated.")


EXAMPLES = [
    ("Example supplier A", date(2019, 2, 11), date(2024, 3, 31), 100_000, 150_000),
    ("Example supplier B", date(2021, 11, 25), date(2025, 3, 31), 500_000, 200_000),
    ("Example supplier C", date(2025, 9, 3), None, 100_000, 120_000),
    ("Example supplier D", date(2017, 8, 14), date(2026, 3, 31), 100_000, 100_000),
    ("Example supplier E", date(1998, 12, 2), date(2026, 3, 31), 180_000_000, 900_000),
    ("Example supplier F", date(2012, 1, 30), date(2019, 3, 31), 7_500_000, 250_000),
    ("Example supplier G", date(2009, 6, 18), date(2026, 3, 31), 25_000_000, 300_000),
]


def supplier_formulas(r):
    behind = f"MAX(0,INT(($D$5-D{r})/365))"
    late = f'IF({behind}=0,"{UP_TO_DATE}",IF({behind}=1,"{ONE_LATE}",IF({behind}=2,"{TWO_LATE}","{SILENT}")))'
    ready = f'$P{r}<>"OK"'
    problems = [
        (f"NOT(ISNUMBER(C{r}))", "Enter the date of incorporation"),
        (f"C{r}>$D$4", "Incorporated after the date of the check"),
        (f'AND(D{r}<>"",NOT(ISNUMBER(D{r})))', "Enter the accounts date as a date"),
        (f"AND(ISNUMBER(D{r}),D{r}<C{r})", "Accounts are older than the company"),
        (f"AND(ISNUMBER(D{r}),D{r}>$D$4)", "Accounts are newer than the check"),
        (f"NOT(ISNUMBER(E{r}))", "Enter the paid up capital as a number"),
        (f"E{r}<0", "Capital cannot be negative"),
        (f'AND(F{r}<>"",NOT(ISNUMBER(F{r})))', "Enter the money at risk as a number"),
    ]
    state = '"OK"'
    for test, message in reversed(problems):
        state = f'IF({test},"{message}",{state})'
    no_accounts = f'OR(G{r}="{SILENT}",G{r}="{NEVER}")'
    rate = f"INDEX({CARD}!{{0}}$5:{{0}}${CARD_LAST},MIN(I{r},{MOST_POINTS})+1)"
    return {
        "A": f'=IF({ready},"",IF({no_accounts},"Ask",RANK(L{r},$L${FIRST}:$L${LAST})+COUNTIF($L${FIRST}:L{r},L{r})-1))',
        "G": f'=IF({ready},"",IF(D{r}<>"",{late},IF(C{r}>EDATE($D$4,-24),"{TOO_NEW}","{NEVER}")))',
        "H": f'=IF({ready},"",INDEX({CARD}!$A$14:$A$17,MATCH(E{r},{CARD}!$C$14:$C$17,1)))',
        "I": f'=IF({ready},"",INDEX({CARD}!$B$5:$B$10,MATCH(G{r},{CARD}!$A$5:$A$10,0))'
        f"+INDEX({CARD}!$B$14:$B$17,MATCH(H{r},{CARD}!$A$14:$A$17,0))"
        f"+IF(($D$4-C{r})/365.25<{CARD}!$C$20,{CARD}!$B$20,0))",
        "J": f'=IF({ready},"",IF({no_accounts},"Unknown",IF(I{r}>={CARD}!$B$25,"High",'
        f'IF(I{r}>={CARD}!$B$24,"Medium","Low"))))',
        "K": f'=IF({ready},"",IF({no_accounts},"not known",{rate.format("$G")}))',
        "L": f'=IF({ready},"",IF({no_accounts},"",{rate.format("$H")}*O{r}))',
        "M": f'=IF({ready},"",IF({no_accounts},"Ask",IF(L{r}*{WORTH}!$C$5>{WORTH}!$C$4,"Yes","No")))',
        "N": f"=IF({ready},P{r},IF({no_accounts},{CARD}!$B$28,"
        f'IF(C{r}>EDATE($D$4,-24),{CARD}!$B$29,IF(M{r}="Yes",{CARD}!$B$30,{CARD}!$B$31))))',
        "O": f'=IF({ready},0,IF(F{r}="",$D$6,F{r}))',
        "P": f'=IF(COUNTA(B{r}:F{r})=0,"",{state})',
    }


def check_sheet(ws):
    layout(
        ws,
        "Supplier check",
        "Fill in the yellow cells. The supplier with the largest expected loss comes first.",
        [9, 25, 14, 14, 16, 14, 26, 20, 9, 11, 13, 14, 11, 58],
    )
    write(ws, "A4", "Date of the check", bold=True)
    entry(ws, "D4", date(2026, 12, 24), "dd mmm yyyy")
    write(ws, "A5", "Newest accounts that are due")
    result(ws, "D5", "=DATE(YEAR(D4)-IF(MONTH(D4)=12,0,1),3,31)", "dd mmm yyyy")
    write(ws, "A6", "Money at risk if the cell is empty, ₹")
    entry(ws, "D6", 100_000, "#,##0")

    table = f"{FIRST}:{{0}}{LAST}"
    write(ws, "G4", "Suppliers with points")
    result(ws, "H4", f"=COUNT(I{table.format('I')})", "0")
    for row, band in enumerate(("High", "Medium", "Low", "Unknown"), start=5):
        write(ws, f"G{row}", f"{band} risk")
        result(ws, f"H{row}", f'=COUNTIF(J{table.format("J")},"{band}")', "0")
    write(ws, "J4", "Money at risk, ₹")
    result(ws, "L4", f"=SUM(O{table.format('O')})", "#,##0")
    write(ws, "J5", "Expected loss a year, ₹")
    result(ws, "L5", f"=SUM(L{table.format('L')})", "#,##0")
    write(ws, "J6", "Checks that pay off")
    result(ws, "L6", f'=COUNTIF(M{table.format("M")},"Yes")', "0")
    note = (
        "Expected loss = yearly closure rate of companies with the same points × money at risk. "
        "It is an average, not a forecast for one supplier."
    )
    write(ws, "A9", note, size=9)
    note = (
        "Leave the accounts date empty when the register shows none. "
        "Money at risk is the usual advance or unpaid delivery."
    )
    write(ws, "A10", note, size=9)

    names = [
        "Check first",
        "Supplier",
        "Incorporated",
        "Newest balance sheet",
        "Paid up capital, ₹",
        "Money at risk, ₹",
        "Accounts",
        "Capital group",
        "Points",
        "Risk",
        "Closed within 6.7 years",
        "Expected loss per year, ₹",
        "Check pays off",
        "Next step",
        "Money used",
        "Input",
    ]
    header(ws, FIRST - 1, names, height=44)
    styles = {"K": "0%", "L": "#,##0", "O": "#,##0"}
    inputs = {"B": "@", "C": "dd mmm yyyy", "D": "dd mmm yyyy", "E": "#,##0", "F": "#,##0"}
    for r in range(FIRST, LAST + 1):
        for column, formula in supplier_formulas(r).items():
            c = write(ws, f"{column}{r}", formula, style=styles.get(column), centre=column != "N")
            c.border = line
        for column, style in inputs.items():
            c = write(ws, f"{column}{r}", None, colour="#0000FF", style=style, centre=column != "B")
            c.fill, c.border = INPUT, line
    for r, values in enumerate(EXAMPLES, start=FIRST):
        for column, value in zip("BCDEF", values):
            ws[f"{column}{r}"].value = value
    ws.column_dimensions["O"].hidden = ws.column_dimensions["P"].hidden = True

    rules = [
        (
            "date",
            "DATE(1850,1,1)",
            "$D$4",
            "C",
            "D",
            "Please enter a date up to the date of the check.",
        ),
        ("decimal", "0", "1000000000000", "E", "F", "Please enter rupees as a number."),
    ]
    for kind, low, high, first, last, message in rules:
        rule = DataValidation(
            type=kind, operator="between", formula1=low, formula2=high, allow_blank=True
        )
        rule.error, rule.errorTitle, rule.showErrorMessage = message, "Supplier check", True
        ws.add_data_validation(rule)
        rule.add(f"{first}{FIRST}:{last}{LAST}")

    def colour_when(area, formula, background, text="FFFFFF"):
        style = dict(
            fill=PatternFill("solid", bgColor=background.lstrip("#")),
            font=Font(bold=True, color=text),
        )
        ws.conditional_formatting.add(area, FormulaRule(formula=[formula], **style))

    risk = f"J{table.format('J')}"
    colour_when(risk, f'$J{FIRST}="High"', BERRY)
    colour_when(risk, f'$J{FIRST}="Medium"', HONEY, INK.lstrip("#"))
    colour_when(risk, f'$J{FIRST}="Low"', OCEAN)
    colour_when(f"M{table.format('M')}", f'$M{FIRST}="Yes"', "#D6E6F0", NAVY.lstrip("#"))
    wrong_input = f'AND($P{FIRST}<>"",$P{FIRST}<>"OK")'
    colour_when(f"N{table.format('N')}", wrong_input, "#F3D9E0", BERRY.lstrip("#"))
    ws.freeze_panes = f"C{FIRST}"
    ws.auto_filter.ref = f"A{FIRST - 1}:N{LAST}"
    ws.print_title_rows = f"{FIRST - 1}:{FIRST - 1}"
    ws.print_area = f"A1:N{FIRST + 39}"


def card_sheet(ws, score):
    layout(
        ws,
        "Score card",
        "One point stands for about twice the odds of closing. Points come from one half of the companies, "
        "closure rates from the other half.",
        [30, 12, 20, 4, 10, 14, 16, 16, 18],
    )
    header(ws, 4, ["Accounts", "Points"])
    for r, name in enumerate(FILING_ORDER, start=5):
        write(ws, f"A{r}", name)
        entry(ws, f"B{r}", FILING_POINTS[name])
    header(ws, 13, ["Paid up capital", "Points", "From ₹"], 20)
    # exactly ₹1 lakh still belongs to the first group
    limits = [0] + [limit + 1 for limit in CAPITAL_LIMITS]
    for r, (name, low) in enumerate(zip(CAPITAL_ORDER, limits), start=14):
        write(ws, f"A{r}", name)
        entry(ws, f"B{r}", CAPITAL_POINTS[name])
        write(ws, f"C{r}", low, style="#,##0", centre=True)
    header(ws, 19, ["Age", "Points", "Limit in years"], 20)
    write(ws, "A20", "Young company")
    entry(ws, "B20", YOUNG_POINTS)
    entry(ws, "C20", YOUNG_YEARS)
    header(ws, 23, ["Risk", "From points"], 20)
    write(ws, "A24", "Medium")
    entry(ws, "B24", MEDIUM_FROM)
    write(ws, "A25", "High")
    entry(ws, "B25", HIGH_FROM)
    header(ws, 27, ["Next step", "Text"], 20)
    steps = {
        "No recent accounts": "No recent accounts: ask for them before paying an advance.",
        "Under 2 years old": "Little history: bank reference and a small first advance.",
        "Check pays off": "Check before the first order: accounts, tax returns, references.",
        "All others": "Usual process.",
    }
    for r, (name, step) in enumerate(steps.items(), start=28):
        write(ws, f"A{r}", name)
        write(ws, f"B{r}", step)

    names = [
        "Points",
        "Companies",
        "Closed within 6.7 years",
        "Closed per year",
        "Share of closures",
    ]
    header(ws, 4, names, first_column=5)
    for r, row in enumerate(score.itertuples(), start=5):
        write(ws, f"E{r}", row.points, centre=True)
        write(ws, f"F{r}", row.companies, style="#,##0", centre=True)
        write(ws, f"G{r}", row.closed / row.companies, style="0.0%", centre=True)
        write(ws, f"H{r}", f"=1-(1-G{r})^(1/$H$16)", style="0.0%", centre=True)
        share = f"=F{r}*G{r}/SUMPRODUCT($F$5:$F${CARD_LAST},$G$5:$G${CARD_LAST})"
        write(ws, f"I{r}", share, style="0.0%", centre=True)
    end = CARD_LAST + 1
    totals = {
        "E": ("All", None),
        "F": (f"=SUM(F5:F{CARD_LAST})", "#,##0"),
        "G": (f"=SUMPRODUCT(F5:F{CARD_LAST},G5:G{CARD_LAST})/F{end}", "0.0%"),
        "H": (f"=1-(1-G{end})^(1/$H$16)", "0.0%"),
        "I": (f"=SUM(I5:I{CARD_LAST})", "0.0%"),
    }
    for column, (value, style) in totals.items():
        write(ws, f"{column}{end}", value, bold=True, style=style, centre=True)
    write(ws, "E16", "Years between the two copies of the register")
    write(ws, "H16", YEARS_BETWEEN, style="0.00", centre=True)
    note = "The rates belong to the points as they are. After a change they are only a rough guide."
    write(ws, "E17", note, size=9)
    write(ws, "E18", "Source: outputs/score_by_points.csv, companies of the test half.", size=9)


def worth_sheet(ws):
    layout(
        ws,
        "Is a check worth it?",
        "Change the yellow cells. All rupee values are examples, because the register holds no prices.",
        [16, 26, 16, 20, 20, 20, 18],
    )
    inputs = [
        ("Cost of one check, ₹", 1_000, "#,##0"),
        ("Part of the loss a check saves", 0.5, "0%"),
        ("Money at risk per supplier, ₹", 100_000, "#,##0"),
        ("New suppliers per year", 1_000, "#,##0"),
    ]
    for r, (label, value, style) in enumerate(inputs, start=4):
        write(ws, f"A{r}", label)
        entry(ws, f"C{r}", value, style)
    yes = f'G11:G{WORTH_LAST},"Yes"'
    results = [
        (
            "Check from points",
            f'=IF(COUNTIF({yes})=0,"none",INDEX(A11:A{WORTH_LAST},MATCH("Yes",G11:G{WORTH_LAST},0)))',
            "0",
        ),
        ("Suppliers to check", f"=SUMIF({yes},B11:B{WORTH_LAST})", "#,##0"),
        ("Share of closures among them", f"=SUMIF({yes},{CARD}!I5:I{CARD_LAST})", "0%"),
        ("Gain per year, ₹", f"=SUMIF({yes},F11:F{WORTH_LAST})", "#,##0"),
    ]
    for r, (label, formula, style) in enumerate(results, start=4):
        write(ws, f"E{r}", label, bold=r == 4)
        result(ws, f"G{r}", formula, style)

    names = [
        "Points",
        "Suppliers with these points",
        "Closed per year",
        "Expected loss per supplier, ₹",
        "Saved minus cost per check, ₹",
        "Gain for all of them, ₹",
        "Worth a check?",
    ]
    header(ws, 10, names)
    signed = "#,##0;-#,##0;0"
    for r in range(11, WORTH_LAST + 1):
        k = r - 6  # row on the score card
        cells = {
            "A": (f"={CARD}!E{k}", "0"),
            "B": (f"=$C$7*{CARD}!F{k}/{CARD}!$F${CARD_LAST + 1}", "#,##0"),
            "C": (f"={CARD}!H{k}", "0.0%"),
            "D": (f"=C{r}*$C$6", "#,##0"),
            "E": (f"=D{r}*$C$5-$C$4", signed),
            "F": (f"=B{r}*E{r}", signed),
            "G": (f'=IF(E{r}>0,"Yes","No")', "@"),
        }
        for column, (formula, style) in cells.items():
            write(ws, f"{column}{r}", formula, style=style, centre=True).border = line
    style = dict(
        fill=PatternFill("solid", bgColor="D6E6F0"), font=Font(bold=True, color=NAVY.lstrip("#"))
    )
    ws.conditional_formatting.add(
        f"A11:G{WORTH_LAST}", FormulaRule(formula=['$G11="Yes"'], **style)
    )

    write(ws, "A21", "Three ways to work", bold=True, size=12, colour=NAVY)
    names = ["Policy", "", "Checks per year", "Cost of the checks, ₹", "Loss saved, ₹", "Gain, ₹"]
    header(ws, 22, names, 20)
    suppliers, loss = f"B11:B{WORTH_LAST}", f"D11:D{WORTH_LAST}"
    policies = [
        ("Check nobody", "0", "0"),
        ("Check everybody", f"SUM({suppliers})", f"SUMPRODUCT({suppliers},{loss})*$C$5"),
        (
            "Check by points",
            "G5",
            f'SUMPRODUCT(--(G11:G{WORTH_LAST}="Yes"),{suppliers},{loss})*$C$5',
        ),
    ]
    for r, (name, checks, saved) in enumerate(policies, start=23):
        cells = {
            "A": name,
            "B": None,
            "C": f"={checks}",
            "D": f"=C{r}*$C$4",
            "E": f"={saved}",
            "F": f"=E{r}-D{r}",
        }
        for column, value in cells.items():
            text = column == "A"
            c = write(ws, f"{column}{r}", value, bold=text, style=signed, centre=not text)
            c.border = line

    write(ws, "A28", "From how many points does a check pay off?", bold=True, size=12, colour=NAVY)
    header(ws, 29, ["Money at risk, ₹", "Points", "Share of suppliers", "Share of closures"], 20)
    for r, money in enumerate((25_000, 50_000, 75_000, 100_000, 250_000, 500_000), start=30):
        entry(ws, f"A{r}", money, "#,##0")
        pays = f"--({CARD}!$H$5:$H${CARD_LAST}*$A{r}*$C$5>$C$4)"
        first = f'=IF(SUMPRODUCT({pays})=0,"none",{MOST_POINTS + 1}-SUMPRODUCT({pays}))'
        companies = f"=SUMPRODUCT({pays},{CARD}!$F$5:$F${CARD_LAST})/{CARD}!$F${CARD_LAST + 1}"
        closures = f"=SUMPRODUCT({pays},{CARD}!$I$5:$I${CARD_LAST})"
        for column, formula, style in (
            ("B", first, "0"),
            ("C", companies, "0%"),
            ("D", closures, "0%"),
        ):
            write(ws, f"{column}{r}", formula, style=style, centre=True).border = line


def checks_sheet(ws):
    layout(ws, "Checks", "The workbook tests itself. Every line should say OK.", [70, 18, 18, 14])
    header(ws, 4, ["Check", "Value", "Expected", "Result"], 22)
    rows = f"{FIRST}:{{0}}{LAST}"
    entered = f'=SUMPRODUCT(--({CHECK}!P{rows.format("P")}<>""))'
    rows = [
        ("Every row with input has points", f"={CHECK}!H4", entered),
        ("All kinds of risk add up to all suppliers", f"=SUM({CHECK}!H5:H8)", f"={CHECK}!H4"),
        (
            "Every place in the order is used once",
            f"=SUM({CHECK}!A{rows.format('A')})",
            f"=COUNT({CHECK}!A{rows.format('A')})*(COUNT({CHECK}!A{rows.format('A')})+1)/2",
        ),
        ("Shares of closures add up to 100%", f"=ROUND({CARD}!I{CARD_LAST + 1},6)", "=1"),
        (
            "Checking by points is never worse than checking nobody or everybody",
            f"=IF({WORTH}!F25>=MAX({WORTH}!F23:F24)-0.001,1,0)",
            "=1",
        ),
    ]
    for r, (name, value, expected) in enumerate(rows, start=5):
        verdict = f'=IF(ABS(B{r}-C{r})<0.000001,"OK","Look here")'
        write(ws, f"A{r}", name)
        write(ws, f"B{r}", value, style="#,##0", centre=True)
        write(ws, f"C{r}", expected, style="#,##0", centre=True)
        write(ws, f"D{r}", verdict, bold=True, centre=True)
        for column in "ABCD":
            ws[f"{column}{r}"].border = line
    style = dict(
        fill=PatternFill("solid", bgColor=BERRY.lstrip("#")), font=Font(bold=True, color="FFFFFF")
    )
    ws.conditional_formatting.add("D5:D9", FormulaRule(formula=['$D5<>"OK"'], **style))


if __name__ == "__main__":
    book = Workbook()
    start = book.active
    start.title = "Start"
    start_sheet(start, pd.read_csv(OUTPUTS / "score_by_band.csv", index_col="band"))
    check_sheet(book.create_sheet("Supplier check"))
    worth_sheet(book.create_sheet("Is a check worth it"))
    card_sheet(book.create_sheet("Score card"), pd.read_csv(OUTPUTS / "score_by_points.csv"))
    checks_sheet(book.create_sheet("Checks"))
    for sheet, colour in zip(book, (NAVY, BERRY, HONEY, OCEAN, "#6B7780")):
        sheet.sheet_properties.tabColor = colour.lstrip("#")
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.fitToHeight = 0 if sheet.title == "Supplier check" else 1
        sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        sheet.sheet_view.tabSelected = sheet.title == "Supplier check"
    book.active = 1
    book.properties.creator = book.properties.lastModifiedBy = "Likhitha Sri Aparna Bethineedi"
    book.properties.title = "Supplier check"
    path = ROOT / "excel" / "supplier_check.xlsx"
    path.parent.mkdir(exist_ok=True)
    book.save(path)
    print("saved", path.name)
