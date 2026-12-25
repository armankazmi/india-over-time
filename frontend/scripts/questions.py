"""The question each dashboard measure answers, and its answer in plain words.

The part of an answer between asterisks is shown in bold. The site translates the wording
before it fills in these fields, so keep whole sentences together:

{value}    the figure as published
{whole}    the figure to the nearest whole number
{about}    "about ", or nothing when the published figure is already whole ({About} at the start)
{rupees}   a percentage as rupees out of every ₹100
{paise}    the same in paise
{after}    what 100 became after a rise or fall of this percentage
{change}   the size of the change since the earlier figure, as a percentage
{since}    the period of that earlier figure
{period}   the period of the latest figure
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from string import Formatter
from typing import NamedTuple


class Question(NamedTuple):
    text: str
    answer: str
    almost_all: str | None = None
    fall: str | None = None


# Listed in the order the dashboard shows them.
QUESTIONS = {
    "inflation": Question(
        "Are prices rising?",
        "Things that cost ₹100 a year earlier cost *₹{after}* in {period}."),
    "food-prices": Question(
        "Is food getting costlier?",
        "Food that cost ₹100 a year earlier cost *₹{after}* in {period}."),
    "gdp-growth": Question(
        "Is the economy growing?",
        "For every ₹100 produced the year before, India produced *₹{after}*, after removing price rises."),
    "output-per-person": Question(
        "How much does India produce per person?",
        "Goods and services worth *US$ {value}* a year for each person, at 2015 prices."),
    "upi": Question(
        "How much do people use UPI?",
        "People and businesses made *{value} crore payments* in {period}."),
    "exports": Question(
        "How much does India sell abroad?",
        "{About}*₹{whole}* for every ₹100 the country produces."),
    "quarterly-growth": Question(
        "Did the economy grow in the latest three months?",
        "For every ₹100 produced in the same months a year earlier, India produced *₹{after}*."),
    "industrial-output": Question(
        "Are factories producing more?",
        "For every 100 units made a year earlier, factories, mines and power plants made *{after}*."),
    "grain-harvest": Question(
        "How much grain does a field give?",
        "*{value} kg* from each hectare of land."),
    "manufacturing": Question(
        "How much do factories add to the economy?",
        "{About}*₹{whole} of every ₹100* the country produces."),
    "investment": Question(
        "How much goes into buildings, roads and machines?",
        "{About}*₹{whole}* for every ₹100 the country produces."),
    "money-from-abroad": Question(
        "How much money do families get from abroad?",
        "About *₹{rupees}* for every ₹100 the country produces."),
    "foreign-investment": Question(
        "How much do foreign companies invest?",
        "About *₹{rupees}* for every ₹100 the country produces, after money taken out."),
    "reserves": Question(
        "How much foreign money does India hold?",
        "The Reserve Bank holds *US$ {value} billion* in foreign money, gold and IMF assets."),

    "gst": Question(
        "How much GST is collected?",
        "*₹{value} lakh crore* in {period}."),
    "fiscal-deficit": Question(
        "Does the government spend more than it earns?",
        "The central government’s gap is about *₹{rupees}* for every ₹100 the country produces."),
    "government-debt": Question(
        "How much does the government owe?",
        "The central government owes {about}*₹{whole}* for every ₹100 the country produces in a year."),
    "bad-loans": Question(
        "Are bank loans being repaid?",
        "Borrowers have stopped repaying about *₹{rupees} of every ₹100* that banks have lent."),

    "life-expectancy": Question(
        "How long do people live?",
        "A baby born now can expect to live about *{value} years*."),
    "infant-deaths": Question(
        "How many babies die in their first year?",
        "*{value} out of every 1,000* babies born."),
    "out-of-pocket": Question(
        "How much do families pay for health care?",
        "Families pay {about}*₹{whole} of every ₹100* spent on health."),
    "vaccination": Question(
        "Are children vaccinated?",
        "{About}*{whole} out of 100* one-year-olds had all three doses against diphtheria, whooping cough and tetanus."),
    "child-stunting": Question(
        "Are children growing well?",
        "{About}*{whole} out of 100* children under five are too short for their age, a sign of poor nutrition."),
    "undernourishment": Question(
        "Do people get enough to eat?",
        "{About}*{whole} out of 100* people regularly eat less than they need."),
    "maternal-deaths": Question(
        "Is childbirth safe for mothers?",
        "*{value} mothers* die for every 1 lakh births."),
    "anaemia": Question(
        "How many women have anaemia?",
        "{About}*{whole} out of 100* women aged 15 to 49 have too little haemoglobin, which carries oxygen in the blood."),
    "tuberculosis": Question(
        "How common is tuberculosis (TB)?",
        "About *{value} new cases* a year for every 1 lakh people."),
    "health-spending": Question(
        "How much does the government spend on health?",
        "About *₹{rupees}* for every ₹100 the country produces."),

    "literacy": Question(
        "How many adults can read and write?",
        "{About}*{whole} out of 100* people aged 15 and over."),
    "reading": Question(
        "Can children in Class 5 read a simple story?",
        "{About}*{whole} out of 100* Class 5 children in villages can read a Class 2 text."),
    "school-retention": Question(
        "Do children finish school?",
        "{About}*{whole} out of 100* who start Class 1 stay until Class 12."),
    "college": Question(
        "How many young people go to college?",
        "There are {about}*{whole} students for every 100* people of college age."),
    "school-internet": Question(
        "Do schools have internet?",
        "{About}*{whole} out of 100* schools say they have a connection."),
    "secondary-school": Question(
        "How many children are in secondary school?",
        "There are {about}*{whole} pupils for every 100* children of that age."),
    "education-spending": Question(
        "How much does the government spend on education?",
        "About *₹{rupees}* for every ₹100 the country produces."),
    "research": Question(
        "How much is spent on research?",
        "About *{paise} paise* for every ₹100 the country produces."),

    "unemployment": Question(
        "How many people cannot find work?",
        "{About}*{whole} out of 100* people who work or want to work were looking for a job."),
    "youth-unemployment": Question(
        "Can young people find work?",
        "{About}*{whole} out of 100* people aged 15 to 29 who work or want to work were looking for a job."),
    "monthly-pay": Question(
        "How much does a regular job pay?",
        "*₹{value} a month* on average."),
    "women-in-work": Question(
        "How many women work or want to?",
        "{About}*{whole} out of 100* women had a job or wanted one."),
    "farm-jobs": Question(
        "How many workers are in farming?",
        "{About}*{whole} out of 100* workers."),
    "farm-wages": Question(
        "Does farm pay buy more than before?",
        "A day’s farm pay for men buys *{change}% more* than in {since}.",
        fall="A day’s farm pay for men buys *{change}% less* than in {since}."),

    "electricity": Question(
        "Do homes have electricity?",
        "{About}*{whole} out of 100* people live in a home with electricity.",
        almost_all="*Almost everyone* lives in a home with electricity."),
    "sanitation": Question(
        "Do people have a toilet of their own?",
        "{About}*{whole} out of 100* people have a clean toilet they do not share with other homes."),
    "drinking-water": Question(
        "Can people get safe drinking water?",
        "{About}*{whole} out of 100* people have a protected water source close to home."),
    "clean-cooking": Question(
        "Do people cook with clean fuel?",
        "{About}*{whole} out of 100* people cook with gas, electricity or another clean fuel."),
    "internet": Question(
        "How many people use the internet?",
        "{About}*{whole} out of 100* people used it in the past three months."),
    "bank-accounts": Question(
        "Do adults have a bank account?",
        "{About}*{whole} out of 100* adults have a bank or mobile-money account."),
    "poverty": Question(
        "How many people live in poverty?",
        "{About}*{whole} out of 100* people lack several basics at once, such as food, schooling or a toilet."),

    "population": Question(
        "How many people live in India?",
        "*{value} crore* people."),
    "births-per-woman": Question(
        "How many children do women have?",
        "*{value} children* on average, at today’s birth rates."),
    "urban": Question(
        "How many people live in towns and cities?",
        "{About}*{whole} out of 100* people."),
    "homicides": Question(
        "How common is murder?",
        "*{value} people* are killed on purpose for every 1 lakh people in a year."),
    "women-in-parliament": Question(
        "How many Lok Sabha members are women?",
        "{About}*{whole} out of 100* seats are held by women."),

    "air-pollution": Question(
        "How clean is the air?",
        "The air holds *{value} micrograms* of fine dust per cubic metre, averaged over a year."),
    "electricity-use": Question(
        "How much electricity do we use?",
        "*{value} units* a year per person, counting homes, farms, offices and factories."),
    "renewables": Question(
        "How much power comes from sun, wind and water?",
        "{About}*{whole} of every 100 units* of electricity come from renewable sources."),
    "forest": Question(
        "How much of India is forest?",
        "{About}*{whole} of every 100 hectares* of land."),
    "carbon": Question(
        "How much carbon dioxide do we release?",
        "*{value} tonnes* a year for each person."),
    "electricity-losses": Question(
        "How much electricity is lost on the way?",
        "{About}*{whole} of every 100 units* are lost in the wires or stolen."),
}

PEOPLE = {f"% of {who}" for who in (
    "people", "adults", "children", "women", "pupils", "workers", "workforce", "young workforce", "seats")}
SHARES = {f"% of {what}" for what in ("schools", "loans", "health spending", "electricity", "land")}


def rounded(value: float, decimals: int) -> Decimal:
    """Round half up, as the site does, and not to the even digit as Python does."""
    return Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), ROUND_HALF_UP)


def grouped(value: Decimal) -> str:
    """Write a number with Indian commas, such as 12,34,567.8."""
    whole, _, fraction = str(value).partition(".")
    head, tail = whole[:-3], whole[-3:]
    pairs = [head[max(end - 2, 0):end] for end in range(len(head), 0, -2)][::-1]
    return ",".join([*pairs, tail]) + (f".{fraction}" if fraction else "")


def fill(template: str, latest: float, decimals: int, **words) -> dict:
    """The wording of the answer, and the values that go into it."""
    value, whole = rounded(latest, decimals), rounded(latest, 0)
    if value < 0 and "{after}" not in template:
        raise ValueError(f"No wording for a figure below zero: {template}")
    fields = {name for _, name, _, _ in Formatter().parse(template) if name}
    values = {
        "value": grouped(value), "whole": str(whole), "about": value != whole, "About": value != whole,
        "rupees": f"{value:.2f}", "paise": f"{value * 100:.0f}", "after": f"{100 + value:.2f}", **words,
    }
    return {"text": template, "values": {name: values[name] for name in values if name in fields}}


def answer(measure: dict) -> dict:
    question = QUESTIONS[measure["id"]]
    _, period, latest = measure["latest"]
    change, template = measure["change"], question.answer
    if question.almost_all and rounded(latest, measure["decimals"]) < rounded(latest, 0) == 100:
        template = question.almost_all
    if question.fall and change["amount"] < 0:
        template = question.fall
    return fill(
        template, latest, measure["decimals"], period=period, since=change and change["since"],
        change=change and str(abs(change["amount"])),
    )


def picture(measure: dict) -> dict | None:
    """How much of the picture to fill for the earlier and latest figures.

    Shares are drawn out of 100. Other figures are drawn against the larger of the two.
    """
    earlier, latest = measure["change"] and measure["change"]["from"], measure["latest"][2]
    values = [value for value in (earlier, latest) if value is not None]
    share = measure["unit"] in PEOPLE | SHARES
    if min(values) < 0 or (len(values) == 1 and not share):
        return None
    full = 100 if share else max(values) or 1
    kind = "people" if measure["unit"] in PEOPLE else "share" if share else "size"
    return {"kind": kind, "filled": [round(value / full, 4) for value in values]}
