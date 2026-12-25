"""The questions on the World page, in the order the page lists them.

Each one is asked of every country, so it does not name India. `shown` is how the figure is
written, and `divide` turns the published unit into the one shown.
"""
from __future__ import annotations

from typing import NamedTuple


class WorldMeasure(NamedTuple):
    group: str
    question: str
    what: str
    shown: str
    decimals: int = 1
    careful: str = ""
    divide: float = 1


FORECAST = "The International Monetary Fund’s forecasts are shaded on the chart. They are not results."
SURVEYS = "Countries run these surveys in different years, so many years have no figure."
ESTIMATE = "This is an estimate, made with the same method for every country."
SCORE = ("Pooled from surveys and expert ratings. Small differences between countries, or from "
         "one year to the next, may not mean anything.")
SAME_PRICES = "The same basket of goods costs the same in every country at these prices, so living costs are taken into account."
GROSS = "It can be over 100 because older and younger pupils count too."

MEASURES = {
    "NY.GDP.PCAP.PP.KD": WorldMeasure(
        "economy", "How much does each country produce per person?",
        "Everything produced in a year, divided by the number of people.",
        "US$ {}", 0, f"{SAME_PRICES} It is not what a typical person earns."),
    "NY.GDP.PCAP.KD": WorldMeasure(
        "economy", "How much is produced per person, at market prices?",
        "Everything produced in a year, divided by the number of people, at 2015 prices and exchange rates.",
        "US$ {}", 0, "Goods and services cost less in poorer countries, which this figure does not take into account."),
    "NY.GDP.MKTP.KD.ZG": WorldMeasure(
        "economy", "How fast is each economy growing?",
        "How much more was produced than in the year before, after removing price rises.", "{}%"),
    "NGDP_RPCH": WorldMeasure(
        "economy", "How fast could each economy grow next?",
        "Yearly growth after removing price rises, with forecasts for the coming years.", "{}%", 1, FORECAST),
    "NY.GDP.MKTP.CD": WorldMeasure(
        "economy", "How big is each economy?",
        "Everything produced in a year, in US dollars of that year.", "US$ {} billion", 0,
        "It also moves with prices and exchange rates.", 1e9),
    "FP.CPI.TOTL.ZG": WorldMeasure(
        "economy", "How fast are prices rising?",
        "How much more people paid for the same things than in the year before.", "{}%"),
    "PCPIPCH": WorldMeasure(
        "economy", "How fast could prices rise next?",
        "Yearly price rises, with forecasts for the coming years.", "{}%", 1, FORECAST),
    "NV.AGR.TOTL.ZS": WorldMeasure(
        "economy", "How much of the economy is farming?",
        "What farming, forestry and fishing add to the economy.", "{}% of GDP"),
    "NV.IND.MANF.ZS": WorldMeasure(
        "economy", "How much of the economy is factories?",
        "What factories and workshops add to the economy.", "{}% of GDP"),
    "NV.SRV.TOTL.ZS": WorldMeasure(
        "economy", "How much of the economy is services?",
        "What shops, transport, banks, offices, schools and other services add to the economy.", "{}% of GDP"),
    "NE.GDI.TOTL.ZS": WorldMeasure(
        "economy", "How much goes into buildings, roads and machines?",
        "Spending on buildings, machines, roads and stocks of goods.", "{}% of GDP"),
    "NY.GNS.ICTR.ZS": WorldMeasure(
        "economy", "How much do countries save?",
        "The part of national income that families, companies and governments do not spend.", "{}% of GDP"),
    "NE.EXP.GNFS.ZS": WorldMeasure(
        "economy", "How much do countries sell abroad?",
        "Goods and services sold to other countries.", "{}% of GDP", 1,
        "Small countries usually trade more for their size."),
    "NE.IMP.GNFS.ZS": WorldMeasure(
        "economy", "How much do countries buy from abroad?",
        "Goods and services bought from other countries.", "{}% of GDP", 1,
        "Small countries usually trade more for their size."),
    "TX.VAL.TECH.MF.ZS": WorldMeasure(
        "economy", "How much of what factories export is high-tech?",
        "Computers, medicines, aircraft and scientific instruments, as a share of factory goods sold abroad.",
        "{}%", 1, "A phone put together from imported parts counts at its full value."),
    "BCA_NGDPD": WorldMeasure(
        "economy", "Do countries earn more from abroad than they pay?",
        "Earnings from exports, work and investments abroad, minus payments. Below zero, a country pays more.",
        "{}% of GDP", 1, FORECAST),
    "BX.KLT.DINV.WD.GD.ZS": WorldMeasure(
        "economy", "How much do foreign companies invest?",
        "Money foreign companies put into businesses in the country, minus what they took out.", "{}% of GDP"),
    "BX.TRF.PWKR.DT.GD.ZS": WorldMeasure(
        "economy", "How much money do families get from abroad?",
        "Money sent home by people abroad, and pay earned abroad for a short time.", "{}% of GDP"),
    "AG.YLD.CREL.KG": WorldMeasure(
        "economy", "How much grain does a field give?",
        "Rice, wheat, maize and other grains harvested from each hectare of land.", "{} kg", 0),

    "GGXWDG_NGDP": WorldMeasure(
        "finance", "How much do governments owe?",
        "The debt of all levels of government, against what the country produces in a year.",
        "{}% of GDP", 1, FORECAST),
    "GGXCNL_NGDP": WorldMeasure(
        "finance", "Do governments spend more than they earn?",
        "What governments receive, minus what they spend. Below zero, they spend more.", "{}% of GDP", 1, FORECAST),
    "rev": WorldMeasure(
        "finance", "How much money do governments receive?",
        "Taxes, fees and other income of all levels of government.", "{}% of GDP"),
    "GC.TAX.TOTL.GD.ZS": WorldMeasure(
        "finance", "How much tax does the central government collect?",
        "Taxes that go to the central government.", "{}% of GDP", 1,
        "State and local taxes are left out, so countries that share out taxes look lower."),
    "FB.AST.NPER.ZS": WorldMeasure(
        "finance", "How many bank loans are not being repaid?",
        "Loans that borrowers have stopped repaying, as a share of all bank loans.", "{}%", 1,
        "Countries do not all count a bad loan in the same way."),
    "FS.AST.PRVT.GD.ZS": WorldMeasure(
        "finance", "How much do people and companies borrow?",
        "Loans and other credit given to families and companies.", "{}% of GDP"),
    "FI.RES.TOTL.CD": WorldMeasure(
        "finance", "How much foreign money and gold do countries hold?",
        "Foreign money, gold and IMF assets held by the central bank at the end of the year.",
        "US$ {} billion", 1, divide=1e9),
    "GOV_WGI_CC.SC": WorldMeasure(
        "finance", "How well is corruption controlled?",
        "A score from 0 to 100. Higher means less corruption is seen.", "{} out of 100", 0, SCORE),
    "GOV_WGI_GE.SC": WorldMeasure(
        "finance", "How well do governments deliver services?",
        "A score from 0 to 100 for public services and how well policies are carried out.", "{} out of 100", 0, SCORE),
    "GOV_WGI_RL.SC": WorldMeasure(
        "finance", "How well are laws followed?",
        "A score from 0 to 100 for courts, police and keeping contracts.", "{} out of 100", 0, SCORE),
    "GOV_WGI_RQ.SC": WorldMeasure(
        "finance", "How good are the rules for business?",
        "A score from 0 to 100 for rules that let companies grow.", "{} out of 100", 0, SCORE),
    "GOV_WGI_VA.SC": WorldMeasure(
        "finance", "How freely can people speak and vote?",
        "A score from 0 to 100 for elections, free speech and free media.", "{} out of 100", 0, SCORE),
    "GOV_WGI_PV.SC": WorldMeasure(
        "finance", "How stable are countries?",
        "A score from 0 to 100. Higher means less risk of political violence.", "{} out of 100", 0, SCORE),

    "SP.DYN.LE00.IN": WorldMeasure(
        "health", "How long do people live?",
        "The years a baby born that year would live if death rates stayed the same.", "{} years", 1, ESTIMATE),
    "SP.DYN.IMRT.IN": WorldMeasure(
        "health", "How many babies die in their first year?",
        "Deaths before the first birthday, for every 1,000 babies born.", "{} per 1,000", 1, ESTIMATE),
    "SH.DYN.NMRT": WorldMeasure(
        "health", "How many babies die in their first month?",
        "Deaths in the first 28 days, for every 1,000 babies born.", "{} per 1,000", 1, ESTIMATE),
    "SH.DYN.MORT": WorldMeasure(
        "health", "How many children die before they turn five?",
        "Deaths before the fifth birthday, for every 1,000 babies born.", "{} per 1,000", 1, ESTIMATE),
    "SH.STA.MMRT": WorldMeasure(
        "health", "How many mothers die in childbirth?",
        "Deaths linked to pregnancy or birth, for every 1 lakh babies born.", "{} per lakh", 0, ESTIMATE),
    "SH.STA.BRTC.ZS": WorldMeasure(
        "health", "How many births have a doctor, nurse or midwife?",
        "Births attended by trained health staff.", "{}%", 1, SURVEYS),
    "SH.IMM.IDPT": WorldMeasure(
        "health", "How many children are vaccinated?",
        "One-year-olds who had three doses against diphtheria, whooping cough and tetanus.", "{}%", 0),
    "SH.IMM.MEAS": WorldMeasure(
        "health", "How many children are vaccinated against measles?",
        "One-year-olds who had a measles vaccine.", "{}%", 0),
    "SH.STA.STNT.ZS": WorldMeasure(
        "health", "How many children are too short for their age?",
        "Children under five who are short for their age, a sign of poor nutrition.", "{}%", 1, SURVEYS),
    "SH.STA.WAST.ZS": WorldMeasure(
        "health", "How many children are too thin?",
        "Children under five who weigh too little for their height.", "{}%", 1, SURVEYS),
    "SN.ITK.DEFC.ZS": WorldMeasure(
        "health", "How many people do not get enough to eat?",
        "People who regularly eat less than a healthy life needs.", "{}%", 1,
        f"{ESTIMATE} The lowest figure published is 2.5%, which can also mean less than that."),
    "SH.ANM.ALLW.ZS": WorldMeasure(
        "health", "How many women have anaemia?",
        "Women aged 15 to 49 with too little haemoglobin, which carries oxygen in the blood.", "{}%", 1, ESTIMATE),
    "SH.STA.OWAD.ZS": WorldMeasure(
        "health", "How many adults are overweight?",
        "Adults who weigh too much for their height, by the international limit.", "{}%", 1, ESTIMATE),
    "SH.PRV.SMOK": WorldMeasure(
        "health", "How many adults use tobacco?",
        "Adults who smoke or chew tobacco.", "{}%", 1, f"{ESTIMATE} Only some years are published."),
    "SH.TBS.INCD": WorldMeasure(
        "health", "How common is tuberculosis (TB)?",
        "New cases in a year for every 1 lakh people.", "{} per lakh", 0, ESTIMATE),
    "SH.MED.PHYS.ZS": WorldMeasure(
        "health", "How many doctors are there?",
        "Doctors for every 1,000 people.", "{} per 1,000", 2,
        "Some countries count only working doctors, and others count everyone who is registered."),
    "SH.MED.NUMW.P3": WorldMeasure(
        "health", "How many nurses and midwives are there?",
        "Nurses and midwives for every 1,000 people.", "{} per 1,000", 2,
        "Some countries count only working nurses, and others count everyone who is registered."),
    "SH.MED.BEDS.ZS": WorldMeasure(
        "health", "How many hospital beds are there?",
        "Hospital beds for every 1,000 people.", "{} per 1,000", 2, "Some countries leave out private hospitals."),
    "SH.XPD.CHEX.GD.ZS": WorldMeasure(
        "health", "How much is spent on health in total?",
        "Health spending by governments, families, insurers and others.", "{}% of GDP"),
    "SH.XPD.GHED.GD.ZS": WorldMeasure(
        "health", "How much do governments spend on health?",
        "Health spending by all levels of government.", "{}% of GDP"),
    "SH.XPD.OOPC.CH.ZS": WorldMeasure(
        "health", "How much do families pay for health care themselves?",
        "What families pay directly, out of every 100 spent on health.", "{}%"),

    "SE.ADT.LITR.ZS": WorldMeasure(
        "education", "How many adults can read and write?",
        "People aged 15 and over who can read and write a short statement.", "{}%", 1,
        f"{SURVEYS} Most rich countries no longer count this."),
    "SE.ADT.LITR.FE.ZS": WorldMeasure(
        "education", "How many women can read and write?",
        "Women aged 15 and over who can read and write a short statement.", "{}%", 1,
        f"{SURVEYS} Most rich countries no longer count this."),
    "SE.ADT.1524.LT.ZS": WorldMeasure(
        "education", "How many young people can read and write?",
        "People aged 15 to 24 who can read and write a short statement.", "{}%", 1,
        f"{SURVEYS} Most rich countries no longer count this."),
    "SE.SEC.CMPT.LO.ZS": WorldMeasure(
        "education", "How many children finish lower secondary school?",
        "Children reaching the last year of lower secondary school, about Class 8 in India, against all children of that age.",
        "{}%", 1, GROSS),
    "SE.SEC.ENRR": WorldMeasure(
        "education", "How many children are in secondary school?",
        "Pupils of any age in secondary school, for every 100 children of that age.", "{} per 100", 1, GROSS),
    "SE.TER.ENRR": WorldMeasure(
        "education", "How many young people go to college?",
        "Students of any age in college, for every 100 people of college age.", "{} per 100", 1, GROSS),
    "SE.TER.CUAT.BA.ZS": WorldMeasure(
        "education", "How many adults have a degree?",
        "People aged 25 and over with a bachelor’s degree or higher.", "{}%", 1, SURVEYS),
    "SE.PRM.ENRL.TC.ZS": WorldMeasure(
        "education", "How many pupils does each teacher have?",
        "Primary school pupils for each teacher.", "{} pupils", 1,
        "It is not the size of a class. Countries count part-time teachers in different ways."),
    "SE.XPD.TOTL.GD.ZS": WorldMeasure(
        "education", "How much do governments spend on education?",
        "Education spending by all levels of government.", "{}% of GDP"),
    "GB.XPD.RSDV.GD.ZS": WorldMeasure(
        "education", "How much is spent on research?",
        "Public and private spending on research and development.", "{}% of GDP", 2),

    "SL.UEM.TOTL.ZS": WorldMeasure(
        "work", "How many people cannot find work?",
        "People without a job who are looking for one, out of all who work or want to.", "{}%", 1,
        f"{ESTIMATE} In poorer countries few people can afford to be without any work, so a low figure does not mean good jobs."),
    "LUR": WorldMeasure(
        "work", "How many cannot find work, by each country’s own count?",
        "Unemployment as each country measures it, with forecasts for the coming years.", "{}%", 1,
        f"Countries measure this in different ways. {FORECAST}"),
    "SL.UEM.1524.ZS": WorldMeasure(
        "work", "How many young people cannot find work?",
        "People aged 15 to 24 without a job who are looking for one, out of all who work or want to.", "{}%", 1, ESTIMATE),
    "SL.UEM.NEET.ZS": WorldMeasure(
        "work", "How many young people are not working or studying?",
        "People aged 15 to 24 who have no job and are not in school or training.", "{}%", 1, SURVEYS),
    "SL.TLF.CACT.FE.ZS": WorldMeasure(
        "work", "How many women work or want to?",
        "Women aged 15 and over who have a job or are looking for one.", "{}%", 1, ESTIMATE),
    "SL.TLF.CACT.MA.ZS": WorldMeasure(
        "work", "How many men work or want to?",
        "Men aged 15 and over who have a job or are looking for one.", "{}%", 1, ESTIMATE),
    "SL.AGR.EMPL.ZS": WorldMeasure(
        "work", "How many workers are in farming?",
        "Workers whose job is in farming, forestry or fishing.", "{}%", 1, ESTIMATE),
    "SL.SRV.EMPL.ZS": WorldMeasure(
        "work", "How many workers are in services?",
        "Workers in shops, transport, offices, schools, hospitals and other services.", "{}%", 1, ESTIMATE),
    "SL.EMP.SELF.ZS": WorldMeasure(
        "work", "How many workers work for themselves?",
        "Farmers, shopkeepers, family helpers and others who do not have an employer.", "{}%", 1, ESTIMATE),
    "SL.GDP.PCAP.EM.KD": WorldMeasure(
        "work", "How much does each worker produce?",
        "Everything produced in a year, divided by the number of workers.", "US$ {}", 0,
        f"{SAME_PRICES} It is not a worker’s pay."),

    "EG.ELC.ACCS.ZS": WorldMeasure(
        "living", "How many people have electricity at home?",
        "People living in a home with an electricity supply.", "{}%"),
    "SH.H2O.BASW.ZS": WorldMeasure(
        "living", "How many people have a protected water source nearby?",
        "People with a protected water source within a 30-minute round trip.", "{}%", 1, ESTIMATE),
    "SH.H2O.SMDW.ZS": WorldMeasure(
        "living", "How many people have safe water at home?",
        "People whose water is at home, there when needed and free from germs and harmful chemicals.", "{}%", 1,
        f"{ESTIMATE} China and some other countries have no figure."),
    "SH.STA.BASS.ZS": WorldMeasure(
        "living", "How many people have a hygienic toilet of their own?",
        "People with a hygienic toilet they do not share with other homes.", "{}%", 1, ESTIMATE),
    "SH.STA.ODFC.ZS": WorldMeasure(
        "living", "How many people have to go to the toilet in the open?",
        "People who use fields, bushes or other open places.", "{}%", 1, ESTIMATE),
    "EG.CFT.ACCS.ZS": WorldMeasure(
        "living", "How many people cook with clean fuel?",
        "People who cook mainly with gas, electricity or another clean fuel.", "{}%", 1, ESTIMATE),
    "IT.NET.USER.ZS": WorldMeasure(
        "living", "How many people use the internet?",
        "People who used the internet in the past three months.", "{}%"),
    "IT.CEL.SETS.P2": WorldMeasure(
        "living", "How many mobile phone connections are there?",
        "Mobile connections for every 100 people.", "{} per 100", 1,
        "It can be over 100 because some people have more than one SIM."),
    "IT.NET.BBND.P2": WorldMeasure(
        "living", "How many broadband lines are there?",
        "Fixed internet lines for every 100 people. Mobile internet is not counted.", "{} per 100", 1,
        "A whole family or office can share one line."),
    "FX.OWN.TOTL.ZS": WorldMeasure(
        "living", "How many adults have a bank account?",
        "People aged 15 and over with a bank or mobile-money account.", "{}%", 1, "The survey is made about every three years."),
    "SI.POV.DDAY": WorldMeasure(
        "living", "How many people are very poor?",
        "People who live on less than US$ 3 a day, at 2021 prices.", "{}%", 1,
        f"{SURVEYS} Some countries ask what people earn, and others, like India, what they use. Those are not fully comparable."),

    "SP.POP.TOTL": WorldMeasure(
        "society", "How many people live in each country?",
        "Estimated number of people in the middle of the year.", "{} crore", 2, divide=1e7),
    "SP.POP.GROW": WorldMeasure(
        "society", "How fast is the population growing?",
        "How many more people there are than in the year before.", "{}%", 2, ESTIMATE),
    "SP.DYN.TFRT.IN": WorldMeasure(
        "society", "How many children do women have?",
        "Children a woman would have in her life at that year’s birth rates.", "{} children", 2, ESTIMATE),
    "SP.ADO.TFRT": WorldMeasure(
        "society", "How many teenage women give birth?",
        "Births in a year for every 1,000 women aged 15 to 19.", "{} per 1,000", 1, ESTIMATE),
    "SP.POP.0014.TO.ZS": WorldMeasure(
        "society", "How many people are children?",
        "People aged 14 or younger.", "{}%", 1, ESTIMATE),
    "SP.POP.65UP.TO.ZS": WorldMeasure(
        "society", "How many people are 65 or older?",
        "People aged 65 and over.", "{}%", 1, ESTIMATE),
    "SP.URB.TOTL.IN.ZS": WorldMeasure(
        "society", "How many people live in towns and cities?",
        "People living in places classed as urban.", "{}%", 1, "Each country decides which places count as urban."),
    "EN.POP.DNST": WorldMeasure(
        "society", "How crowded is each country?",
        "People for every square kilometre of land.", "{} people", 0),
    "SG.GEN.PARL.ZS": WorldMeasure(
        "society", "How many members of parliament are women?",
        "Seats held by women in parliament, or in its lower house where there are two.", "{}%"),
    "VC.IHR.PSRC.P5": WorldMeasure(
        "society", "How many people are killed by others?",
        "People killed on purpose in a year, for every 1 lakh people.", "{} per lakh", 1,
        "Countries record these deaths in different ways."),

    "EG.USE.ELEC.KH.PC": WorldMeasure(
        "environment", "How much electricity does each person use?",
        "Electricity used by homes, farms, offices and factories, divided by the number of people.", "{} units", 0,
        "One unit is a kilowatt-hour, as on an electricity bill."),
    "EG.ELC.RNEW.ZS": WorldMeasure(
        "environment", "How much electricity comes from renewables?",
        "Electricity made from water, wind, sun and other renewable sources.", "{}%"),
    "EG.ELC.COAL.ZS": WorldMeasure(
        "environment", "How much electricity comes from coal?",
        "Electricity made by burning coal.", "{}%"),
    "EG.ELC.LOSS.ZS": WorldMeasure(
        "environment", "How much electricity is lost on the way?",
        "Electricity that is made but lost in the wires or stolen on the way to users.", "{}%"),
    "EG.USE.PCAP.KG.OE": WorldMeasure(
        "environment", "How much energy does each person use?",
        "All energy used, given as the oil that would hold as much, divided by the number of people.", "{} kg of oil", 0),
    "EG.IMP.CONS.ZS": WorldMeasure(
        "environment", "How much energy comes from abroad?",
        "Energy bought from abroad, minus energy sold. Below zero, a country sells more than it buys.", "{}%"),
    "EN.GHG.CO2.PC.CE.AR5": WorldMeasure(
        "environment", "How much carbon dioxide does each person cause?",
        "Emissions from fuel and industry divided by the number of people.", "{} tonnes", 2, ESTIMATE),
    "EN.GHG.ALL.PC.CE.AR5": WorldMeasure(
        "environment", "How much warming gas does each person cause?",
        "Carbon dioxide, methane and other warming gases, divided by the number of people.", "{} tonnes", 2,
        f"{ESTIMATE} Changes in forests and land are left out."),
    "EN.GHG.CO2.MT.CE.AR5": WorldMeasure(
        "environment", "How much carbon dioxide does each country cause?",
        "Emissions from fuel and industry in a year.", "{} million tonnes", 0, ESTIMATE),
    "EN.ATM.PM25.MC.M3": WorldMeasure(
        "environment", "How much fine dust is in the air?",
        "PM2.5, dust small enough to enter the lungs, in each cubic metre of air.", "{} µg", 1, ESTIMATE),
    "AG.LND.FRST.ZS": WorldMeasure(
        "environment", "How much land is forest?",
        "Land under natural or planted trees, not counting orchards and city parks.", "{}%"),
    "ER.LND.PTLD.ZS": WorldMeasure(
        "environment", "How much land is protected for nature?",
        "National parks, reserves and other protected land.", "{}%"),
    "ER.H2O.FWST.ZS": WorldMeasure(
        "environment", "How much of its fresh water does a country use?",
        "Water taken from rivers, lakes and the ground, out of what can be used without harming nature.", "{}%", 1,
        "It can be over 100 when a country uses more than nature replaces."),
}

# Sets a reader can put on the chart at once. The first one is worked out from the population.
MOST_PEOPLE = 5
COUNTRY_SETS = [
    ("most-people", "The largest populations", None),
    ("south-asia", "South Asia", ["AFG", "BGD", "BTN", "MDV", "NPL", "PAK", "LKA"]),
    ("g7", "Rich countries (G7)", ["CAN", "FRA", "DEU", "ITA", "JPN", "GBR", "USA"]),
    ("study", "Countries in our study", ["CHN", "IDN", "VNM", "BGD", "BRA", "ZAF"]),
]

# The World Bank writes these names in a form made for sorted lists.
COUNTRY_NAMES = {
    "BHS": "Bahamas", "BRN": "Brunei", "COD": "DR Congo", "COG": "Congo", "CIV": "Côte d’Ivoire",
    "EGY": "Egypt", "FSM": "Micronesia", "GMB": "Gambia", "IRN": "Iran", "KGZ": "Kyrgyzstan",
    "KOR": "South Korea", "LAO": "Laos", "PRK": "North Korea", "RUS": "Russia", "SOM": "Somalia",
    "SVK": "Slovakia", "SYR": "Syria", "TUR": "Türkiye", "VEN": "Venezuela", "VNM": "Vietnam",
    "YEM": "Yemen",
}
