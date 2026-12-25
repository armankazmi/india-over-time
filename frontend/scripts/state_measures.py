"""The questions on each state's page, in the order the page shows them.

The page shows the figure right after the question, so the figure must answer it: "How many
young people cannot find work?", not "Can young people find work?".

`answer` uses the same marks as questions.py. `shown` is the short form of the figure.
"""
from __future__ import annotations

from typing import NamedTuple


class StateMeasure(NamedTuple):
    id: str
    group: str
    question: str
    answer: str
    shown: str
    source: str
    decimals: int = 1
    note: str = ""
    # Totals grow with the number of people, so they are not compared between states.
    is_total: bool = False


SURVEY = "nfhs.key_indicators"
ACCESS = "nfhs.household_access"
NUTRITION = "nfhs.nutrition"
VITALS = "orgi.srs_state_outcomes"
JOBS = "mospi.plfs_states"
SPENDING = "mospi.hces_states"

OUT_OF_100 = "{About}*{whole} out of 100* "
PER_BIRTHS = "*{value} out of every 1,000* babies born."
NOT_COST_OF_LIVING = "Prices differ between states, so the same money buys more in some than in others."

MEASURES = [
    StateMeasure(
        "inflation", "economy", "How fast are prices rising?",
        "Things that cost ₹100 a year earlier cost *₹{after}* in {period}.",
        "{}%", "mospi.cpi_2024_current", decimals=2),
    StateMeasure(
        "output-per-person", "economy", "How much does the state produce per person?",
        "Goods and services worth *₹{value}* a year for each person.",
        "₹{}", "rbi_subscription.state_income", decimals=0,
        note="This is the value of everything produced in the state, shared equally. It is not what a "
             "typical family earns. The figure for India is national income per person."),
    StateMeasure(
        "village-spending", "economy", "How much does a person in a village spend?",
        "*₹{value} a month* on average.", "₹{}", SPENDING, decimals=0,
        note=f"Leaves out things received free, such as ration grain. {NOT_COST_OF_LIVING}"),
    StateMeasure(
        "town-spending", "economy", "How much does a person in a town spend?",
        "*₹{value} a month* on average.", "₹{}", SPENDING, decimals=0,
        note=f"Leaves out things received free, such as ration grain. {NOT_COST_OF_LIVING}"),

    StateMeasure(
        "gst", "finance", "How much GST is collected here?",
        "*₹{value} crore* in {period}.", "₹{} crore", "gst.state_monthly_gross", decimals=0,
        note="Before refunds. Leaves out GST on goods brought in from abroad.", is_total=True),

    StateMeasure(
        "life-expectancy", "health", "How long do people live?",
        "A baby born now can expect to live about *{value} years*.", "{} years", VITALS),
    StateMeasure(
        "infant-deaths", "health", "How many babies die in their first year?",
        PER_BIRTHS, "{} per 1,000", VITALS, decimals=0),
    StateMeasure(
        "first-month-deaths", "health", "How many babies die in their first month?",
        PER_BIRTHS, "{} per 1,000", VITALS, decimals=0),
    StateMeasure(
        "under-five-deaths", "health", "How many children die before they turn five?",
        PER_BIRTHS, "{} per 1,000", VITALS, decimals=0),
    StateMeasure(
        "maternal-deaths", "health", "How many mothers die in childbirth?",
        "*{value} mothers* die for every 1 lakh births.", "{} per lakh", VITALS, decimals=0),
    StateMeasure(
        "hospital-births", "health", "How many births take place in a hospital or clinic?",
        OUT_OF_100 + "births took place in a hospital, clinic or health centre.", "{}%", SURVEY),
    StateMeasure(
        "caesareans", "health", "How many babies are born by operation?",
        OUT_OF_100 + "births were by caesarean section.", "{}%", SURVEY),
    StateMeasure(
        "vaccination", "health", "How many children are vaccinated?",
        OUT_OF_100 + "one-year-olds had all their basic vaccines.", "{}%", SURVEY,
        note="Basic vaccines protect against tuberculosis, polio, diphtheria, whooping cough, tetanus and "
             "measles. Based on vaccination cards or what mothers remember."),
    StateMeasure(
        "child-stunting", "health", "How many children are too short for their age?",
        OUT_OF_100 + "children under five are short for their age, a sign of poor nutrition.",
        "{}%", NUTRITION),
    StateMeasure(
        "child-underweight", "health", "How many children weigh too little?",
        OUT_OF_100 + "children under five weigh too little for their age.", "{}%", NUTRITION),
    StateMeasure(
        "child-wasting", "health", "How many children are too thin?",
        OUT_OF_100 + "children under five weigh too little for their height.", "{}%", NUTRITION),
    StateMeasure(
        "child-anaemia", "health", "How many young children have anaemia?",
        OUT_OF_100 + "children aged six months to under five years have too little haemoglobin, "
        "which carries oxygen in the blood.", "{}%", NUTRITION),
    StateMeasure(
        "anaemia", "health", "How many women have anaemia?",
        OUT_OF_100 + "women aged 15 to 49 have too little haemoglobin, which carries oxygen in the blood.",
        "{}%", NUTRITION),
    StateMeasure(
        "overweight-women", "health", "How many women are overweight?",
        OUT_OF_100 + "women aged 15 to 49 weigh more than is healthy for their height.", "{}%", SURVEY),
    StateMeasure(
        "tobacco-men", "health", "How many men use tobacco?",
        OUT_OF_100 + "men aged 15 and over smoke or chew it.", "{}%", SURVEY),
    StateMeasure(
        "ayushman-cards", "health", "How many Ayushman health cards are there?",
        "*{value} lakh cards* by {period}.", "{} lakh", "pmjay.cards_admissions", decimals=2,
        note="Counts cards from the central scheme, the state’s own additions and people aged 70 and over.",
        is_total=True),
    StateMeasure(
        "ayushman-hospital-stays", "health", "How many hospital stays has Ayushman covered?",
        "*{value} lakh stays* by {period}.", "{} lakh", "pmjay.cards_admissions", decimals=2,
        note="Counts all stays since the scheme began, for the same mix of people as the cards.",
        is_total=True),

    StateMeasure(
        "women-schooling", "education", "How many women studied up to Class 10?",
        OUT_OF_100 + "women aged 15 to 49 had ten or more years of schooling.", "{}%", SURVEY),
    StateMeasure(
        "men-schooling", "education", "How many men studied up to Class 10?",
        OUT_OF_100 + "men aged 15 to 49 had ten or more years of schooling.", "{}%", SURVEY),
    StateMeasure(
        "girls-ever-at-school", "education", "How many women and girls have been to school?",
        OUT_OF_100 + "women and girls aged six and over went to school at some time.", "{}%", SURVEY),
    StateMeasure(
        "preschool", "education", "How many small children go to preschool?",
        OUT_OF_100 + "children aged two to four went to preschool.", "{}%", SURVEY),

    StateMeasure(
        "unemployment", "work", "How many people cannot find work?",
        OUT_OF_100 + "people who work or want to work were without a job.", "{}%", JOBS,
        note="A yearly figure, based on what people did for most of the year. The dashboard’s monthly "
             "figure looks at one week, so it is higher."),
    StateMeasure(
        "youth-unemployment", "work", "How many young people cannot find work?",
        OUT_OF_100 + "people aged 15 to 29 who work or want to work were without a job.", "{}%", JOBS,
        note="A yearly figure, based on what people did for most of the year. The dashboard’s monthly "
             "figure looks at one week, so it is higher."),
    StateMeasure(
        "women-in-work", "work", "How many women work or want to?",
        OUT_OF_100 + "women aged 15 and over had a job or wanted one.", "{}%", JOBS),
    StateMeasure(
        "monthly-pay", "work", "How much does a regular job pay?",
        "*₹{value} a month* on average.", "₹{}", JOBS, decimals=0,
        note=f"Leaves out daily-wage workers and people who work for themselves. {NOT_COST_OF_LIVING}"),
    StateMeasure(
        "farm-pay", "work", "How much does a day of farm work pay?",
        "*₹{value} a day* on average for men.", "₹{}", "rbi_states.rural_wages", decimals=0,
        note=f"The source has no matching figure for women. {NOT_COST_OF_LIVING}"),
    StateMeasure(
        "farming-families", "work", "How many families farm?",
        "*{value} families* in {period}.", "{}", "mospi.sas_agricultural_households", decimals=0,
        is_total=True),
    StateMeasure(
        "pm-kisan", "work", "How many farmers get PM-KISAN money?",
        "*{value} farmers* received the {period}.", "{}", "pmkisan.beneficiaries", decimals=0,
        note="PM-KISAN is a central payment to families that own farmland.", is_total=True),

    StateMeasure(
        "electricity", "living", "How many people have electricity at home?",
        OUT_OF_100 + "people live in a home with electricity.", "{}%", ACCESS),
    StateMeasure(
        "drinking-water", "living", "How many people have a protected water source?",
        OUT_OF_100 + "people live in a home that uses a protected water source, such as a tap or covered well.",
        "{}%", ACCESS, note="Having a protected source does not mean that the water was tested."),
    StateMeasure(
        "sanitation", "living", "How many people have a hygienic toilet of their own?",
        OUT_OF_100 + "people live in a home with a hygienic toilet that is not shared.", "{}%", ACCESS),
    StateMeasure(
        "clean-cooking", "living", "How many homes cook with clean fuel?",
        OUT_OF_100 + "homes cook with gas, electricity or another clean fuel.", "{}%", ACCESS),
    StateMeasure(
        "bank-accounts", "living", "How many homes have a bank account?",
        OUT_OF_100 + "homes have someone with a bank or post office account.", "{}%", SURVEY),
    StateMeasure(
        "women-phone", "living", "How many women have a mobile phone?",
        OUT_OF_100 + "women aged 15 to 49 have a mobile phone that they use themselves.", "{}%", SURVEY),
    StateMeasure(
        "women-internet", "living", "How many women have used the internet?",
        OUT_OF_100 + "women aged 15 to 49 have used it at some time.", "{}%", SURVEY),
    StateMeasure(
        "men-internet", "living", "How many men have used the internet?",
        OUT_OF_100 + "men aged 15 to 49 have used it at some time.", "{}%", SURVEY),
    StateMeasure(
        "women-property", "living", "How many homes have a woman who owns land or a house?",
        OUT_OF_100 + "homes, whether she owns it alone or with others.", "{}%", SURVEY),

    StateMeasure(
        "births-per-woman", "society", "How many children do women have?",
        "*{value} children* on average, at today’s birth rates.", "{} children", VITALS),
    StateMeasure(
        "child-marriage", "society", "How many girls marry before 18?",
        OUT_OF_100 + "women aged 20 to 24 had married before they turned 18.", "{}%", SURVEY),
    StateMeasure(
        "violence-at-home", "society", "How many wives have faced violence from their husband?",
        OUT_OF_100 + "women aged 18 to 49 who have ever been married.", "{}%", SURVEY,
        note="Counts what women told the survey, so the true figure may be higher."),
    StateMeasure(
        "older-people", "society", "How many people are 60 or older?",
        OUT_OF_100 + "people.", "{}%", SURVEY),
]
