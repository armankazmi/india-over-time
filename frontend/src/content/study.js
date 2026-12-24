// The words of the study. Figures come from data/study.json, so do not type them here.
// A part with a `finding` must begin its answer to match that finding's result:
// Yes, Partly, Little change or No. The study page shows that result beside the part's
// title, so the title must be a question that it answers. tests/pageText.test.js checks this.

export const ANSWERS = {
  Supported: 'Yes',
  'Partially supported': 'Partly',
  'Broadly unchanged': 'Little change',
  'Not supported': 'No',
}

export const STUDY = {
  title: 'India before and after 2014',
  lead: 'What changed in people’s lives and in the economy, and what did not? This study compares official figures from the ten years up to 2014 with the years since.',
  why: 'Elections in 2014 brought a new government, and people often argue about whether life improved before or after it. We use the year only as a dividing line. The figures show what changed. They cannot show who caused it.',
  how: [
    'We use official figures from the Government of India, the Reserve Bank of India and the World Bank.',
    'Where a record is long enough, we compare the average of the ten years before with the average of the ten years after.',
    'Many records are too short for that. We then compare the oldest and newest figures that were measured in the same way, and say so if both come after 2014.',
    'Where an answer is yes, partly, little change or no, a rule decides it. The chapters state each rule.',
    'If the figures cannot answer a question fairly, we say that instead of guessing.',
  ],
  limits: [
    'Who deserves credit or blame. World prices, the pandemic, the weather, state governments and older policies all matter too.',
    'What would have happened with a different government.',
    'Whether India did well overall. We do not add the answers into one score, because that would hide the differences.',
  ],
}

// `cover` names the rows of data/study.json that stand for the chapter on the study page.
export const CHAPTERS = [
  {
    id: 'economic-growth',
    topic: 'Economic growth',
    title: 'Did India’s economy grow faster or slower after 2014?',
    short: 'Slower, if you count every year. About the same, if you set aside the years of crisis.',
  },
  {
    id: 'prices',
    topic: 'Prices',
    title: 'Did prices rise faster or slower after 2014?',
    cover: { figure: 'countries', rows: ['India', 'Typical other country'], caption: 'Average rise in prices a year' },
    short: 'Slower. Prices kept rising, but by less each year than in the ten years before.',
    more: 'Prices also rose more slowly in similar countries. In villages, farm workers’ pay grew slightly faster than the cost of food, fuel, health care and schooling.',
    parts: [
      {
        title: 'How fast did prices rise?',
        text: 'This uses the prices paid by the families of industrial workers. It is the only official Indian measure that covers both periods in the same way.',
        figures: [{ key: 'inflation', note: 'One year is left out on each side, because the measure was restarted on a new base in those years.' }],
      },
      {
        title: 'Was India different from other countries?',
        text: 'Prices rose more slowly in both India and the typical country we compared it with. India’s prices rose faster than theirs in both periods, but the gap became smaller.',
        figures: [{ key: 'countries', note: 'Average rise in prices a year. “Typical” is the middle of China, Indonesia, Viet Nam, Bangladesh, Brazil and South Africa. This uses a different measure of prices from the chart above.' }],
      },
      {
        finding: 'E6',
        title: 'Did pay keep up with the cost of essentials?',
        answer: 'Partly. Farm workers’ pay kept up, but the cost of health care and food rose faster than prices in general.',
        text: 'We looked at four things that families cannot easily avoid paying for.',
        figures: [
          { key: 'essentials', title: 'How much prices rose across India', unit: '%' },
          { key: 'pay', title: 'How much pay and prices rose in villages', unit: '%', note: 'Pay is for men doing farm work.' },
        ],
        rule: 'Yes needs two things: at least three of the four essentials rising no faster than prices in general, and farm pay rising at least as fast as all four. Only the second was true.',
        caution: 'House rent is not included, because this measure of rent covers only towns and cities.',
      },
    ],
    limits: [
      'What any one family paid. Families that spend more on food or medicine face different price rises.',
      'Whether things are cheap. Slower price rises still mean higher prices.',
      'Why price rises slowed. Oil prices, harvests, interest rates and world trade all play a part.',
    ],
    measures: ['inflation', 'farm-wages'],
  },
  {
    id: 'government-money',
    topic: 'Government money',
    title: 'Did the central government manage its money differently after 2014?',
    cover: { figure: ['assets', 'interest'], rows: ['Share of spending', 'Debt, compared with GDP'], names: ['Lasting things, share of spending', 'Debt, compared with GDP'] },
    short: 'In some ways. It spent a bigger share on roads, railways and other lasting things. Compared with the economy, it borrowed about as much each year, and now owes more.',
    more: 'This chapter is about the central government only. State governments have their own budgets.',
    parts: [
      {
        title: 'Did it borrow more each year?',
        text: 'The deficit is the gap between what the government spends and what it receives. It fills the gap by borrowing. Compared with the size of the economy, the average gap was about the same in both periods. It was much larger during the pandemic.',
        figures: [{ key: 'deficit', note: 'Average yearly deficit, as a share of everything the country produced (GDP).' }],
      },
      {
        finding: 'E2',
        title: 'Did more money go into lasting things?',
        answer: 'Yes. A bigger share now goes into things that last, such as roads, railways and buildings.',
        text: 'Most government money pays for salaries, pensions, interest and subsidies. The rest builds or buys things that will be used for years.',
        figures: [
          { key: 'assets', title: 'The two periods', note: 'The earlier average includes some one-off transfers of money that did not build anything.' },
          { key: 'wider', title: 'The recent increase', note: 'This wider measure also counts money given to states to build lasting things.' },
          { key: 'targets', title: 'Planned and actual deficit, as a share of GDP (%)' },
        ],
        rule: 'Yes needs the share to rise by at least 5 points from 2019-20, and the deficit to be within 0.3 points of the plan in at least half of the years shown.',
      },
      {
        finding: 'E7',
        title: 'Can it afford the interest on its debt?',
        answer: 'Yes. Interest takes about the same share of its income as before the pandemic, but the debt itself is larger.',
        text: 'When interest takes more of the government’s income, less is left for everything else.',
        figures: [
          { key: 'burden', title: 'Since just before the pandemic' },
          { key: 'interest', title: 'The longer view', note: 'The interest figures are ten-year averages. The debt figures are for single years.' },
        ],
        rule: 'Yes needs interest to stay within 2 points of its 2019-20 share, and tax collected to be at least as large a share of GDP as it was then.',
        caution: 'Over the full ten years, interest took a slightly bigger share than in the ten years before.',
      },
      {
        finding: 'E10',
        title: 'Did the tax mix change?',
        answer: 'Little change. Taxes on income and profits bring in about the same share as before.',
        text: 'Direct taxes are paid on what people and companies earn. Indirect taxes, such as GST, are added to the price of what people buy, so rich and poor pay the same rate.',
        figures: [{ key: 'taxes', note: 'The central government’s share of tax revenue, after giving states their part.' }],
        rule: 'A change of less than 2 points counts as little change.',
        caution: 'The share did not stay still. It fell a long way before it came back.',
      },
    ],
    limits: [
      'Whether the money was spent well. A bigger share for roads does not show how good the roads are.',
      'The finances of state governments, which run most schools, hospitals and police.',
      'Who really bears each tax.',
    ],
    measures: ['fiscal-deficit', 'government-debt', 'gst'],
  },
  {
    id: 'work-and-pay',
    topic: 'Work and pay',
    title: 'Did work and pay get better after 2014?',
    cover: { figure: 'working', rows: ['Working', 'Women working or looking for work'] },
    short: 'More people work than in 2011-12, and salaried jobs are a little more secure. Village pay grew far more slowly than average income.',
    more: 'The survey that counts jobs was replaced in 2017-18, so comparisons across that year are less certain.',
    parts: [
      {
        finding: 'E5',
        title: 'Are more people working?',
        answer: 'Partly. More than in 2011-12, but fewer than in 2004-05.',
        text: 'This is the share of everyone aged 15 and over who had work or was looking for it. It fell for years and then rose. Most of the change, in both directions, was among women.',
        figures: [{ key: 'working', note: 'The first two years come from the older survey and the last two from the newer one.' }],
        rule: 'Yes needs the share working, and the share working or looking for work, to be at least as high as in 2004-05. Partly means that both are at least as high as in 2011-12.',
        caution: 'If we use only the newer survey, from 2017-18, the answer is yes. The choice of starting year matters here.',
      },
      {
        finding: 'E11',
        title: 'Do more workers have a regular salary?',
        answer: 'Yes, in each of the four groups measured. But the share for all workers together has slipped.',
        text: 'A regular salaried job is more likely to bring a contract, paid leave and a pension. Both statements can be true at once: many of the people who joined the workforce were in groups where salaried jobs are rare, such as women in villages.',
        figures: [{ key: 'salaried', note: 'Share of workers with a regular wage or salary. The older survey did not publish the figure for all workers.' }],
        rule: 'Yes needs the share to be higher in 2023-24 than in 2011-12 in all four groups.',
        caution: 'If we use only the newer survey, from 2017-18, the share rose in only two of the four groups.',
      },
      {
        finding: 'E12',
        title: 'Are salaried jobs more secure?',
        answer: 'Yes, a little. But nearly half of these workers still have no paid leave, and more than half have no social security.',
        text: 'These figures show the share of salaried workers who go without each protection, so a lower number is better.',
        figures: [{ key: 'security', note: 'Salaried workers outside farming only. Most workers in India are not salaried, and the survey does not ask them.' }],
        rule: 'Yes needs all three shares to be lower in 2023-24 than in 2011-12.',
        caution: 'The share without social security has risen since 2017-18.',
      },
      {
        finding: 'E4',
        title: 'Did village pay keep up with average income?',
        answer: 'Partly. Pay kept up with prices, but average income grew much faster.',
        text: 'The bars show how much each grew in a year after removing the effect of rising prices.',
        figures: [{ key: 'wages', unit: '% a year', note: 'Daily pay of men doing farm work and other labouring work in villages. Income per person is GDP divided by the population.' }],
        rule: 'Yes needs pay to grow at least half as fast as income per person. Partly means that pay grew faster than prices, but by less than that.',
      },
      {
        finding: 'E3',
        title: 'Are more jobs and businesses on the books?',
        answer: 'Partly. Many more are registered, but the share of workers with a salary did not rise.',
        text: 'Being registered can bring legal protection, and makes tax easier to collect. We looked at businesses registered for GST, people joining the provident fund, and the share of all workers with a salary, which is shown above.',
        figures: [{ key: 'formal', note: 'One lakh is 100,000. Provident fund figures include people who left and came back, so they are not a count of new jobs.' }],
        rule: 'Yes needs all three to rise. Partly means that two did.',
      },
    ],
    limits: [
      'How good or safe the work is, beyond the few things the survey asks about.',
      'What self-employed people earn, although they are the largest group of workers.',
      'Unemployment before and after 2014. The two surveys measured it too differently to compare.',
    ],
    measures: ['unemployment', 'women-in-work', 'farm-wages'],
  },
  {
    id: 'health',
    topic: 'Health',
    title: 'Did people’s health improve after 2014?',
    cover: { figure: ['survival', 'gains'], rows: ['Infant deaths, per 1,000 births', 'Women: years of life gained'] },
    short: 'Yes, and it was improving before 2014 too. Some gains have slowed, and the government still spends little on health compared with similar countries.',
    parts: [
      {
        finding: 'D4',
        title: 'Are fewer mothers and babies dying?',
        answer: 'Yes. All five figures we checked got better.',
        text: 'Fewer babies and mothers died, people lived longer, and more children were born in a hospital and vaccinated.',
        figures: [{ key: 'survival', note: 'Hospital births and vaccination come from a survey whose first round here was in 2015-16, after 2014.' }],
        rule: 'Yes needs at least four of the five to be better than at the start.',
        caution: 'Infant deaths were falling before 2014 too, and by more each year than they have since.',
      },
      {
        finding: 'D5',
        title: 'Are people gaining years of life as fast as before?',
        answer: 'Partly. Men and women both live longer, but both gained less than in the ten years before.',
        text: 'Women live longer than men in most countries. In India the gap has grown.',
        figures: [{ key: 'gains', note: 'Life expectancy is measured over five years at a time. “2014” means 2010-14, and “2024” means 2020-24, which includes the pandemic.' }],
        rule: 'Yes needs both men and women to gain at least as fast as before, and the gap not to widen faster than before.',
      },
      {
        finding: 'D6',
        title: 'Is government health spending rising faster than before, and than elsewhere?',
        answer: 'Partly. Spending rose faster than before 2014, but not as fast as in similar countries.',
        text: 'We compare spending with the size of the economy, so rich and poor countries can be compared fairly.',
        figures: [
          { key: 'spending', title: 'Rise in spending, in points of GDP' },
          { key: 'levels', title: 'Government health spending, % of GDP' },
        ],
        rule: 'Yes needs spending to rise faster than it did before 2014, and at least as much as in the typical country of the six.',
      },
      {
        finding: 'D7',
        title: 'Do more families have health cover?',
        answer: 'Yes. Cover more than doubled, and it rose more in villages than in towns.',
        text: 'This is the share of homes where at least one person has health insurance or belongs to a health scheme.',
        figures: [{ key: 'insurance' }],
        rule: 'Yes needs cover to rise across India, and to rise at least as much in villages as in towns.',
        caution: 'One covered person is enough for a home to count. The figure does not show whether the cover was used, or whether it paid the bill.',
      },
      {
        finding: 'D8',
        title: 'Do more families use government hospitals and clinics?',
        answer: 'Yes. The share that usually goes elsewhere has fallen.',
        text: 'The survey also asks the families who go elsewhere for their reasons. Fewer now say that no clinic is near or that care is poor. More say that the wait is too long.',
        figures: [
          { key: 'clinics', title: 'Homes that do not usually use government care' },
          { key: 'reasons', title: 'Their reasons', note: 'Share of the homes that go elsewhere. A family can give more than one reason.' },
        ],
        rule: 'Yes needs the share that goes elsewhere to fall by more than 5 points from 2005-06.',
        caution: 'The newest survey, for 2023-24, has not published this figure.',
      },
    ],
    limits: [
      'How good the care was.',
      'Differences between states, which are large. The States page shows them.',
      'The full effect of the pandemic on health.',
    ],
    measures: ['infant-deaths', 'maternal-deaths', 'life-expectancy', 'out-of-pocket'],
  },
  {
    id: 'learning',
    topic: 'Learning',
    title: 'Are children in villages learning more than in 2014?',
    cover: { figure: 'skills', rows: ['Can read a Class 2 story', 'Can do division'], caption: 'Class 5 children in villages' },
    short: 'A little more. Arithmetic improved, reading barely moved, and about half of Class 5 children still cannot read a Class 2 story.',
    parts: [
      {
        finding: 'D3c',
        title: 'Can more children read and do division than in 2014?',
        answer: 'Yes, slightly more can than in 2014. The gain in reading is very small.',
        text: 'Volunteers test children at home, so the results do not depend on what schools report. Fewer children could do either task in 2022, after the pandemic had closed schools. Both figures have since recovered.',
        figures: [{ key: 'skills', note: 'Share of Class 5 children in villages.' }],
        rule: 'Yes only needs both figures to be at least as high as in 2014. It is an easy test to pass.',
      },
    ],
    limits: [
      'Towns and cities. The survey covers villages only.',
      'Older children, and subjects other than reading and arithmetic.',
      'Whether more children stay in school than in 2014. We could not find figures that compare fairly.',
    ],
    measures: ['reading', 'school-retention', 'school-internet'],
  },
  {
    id: 'government',
    topic: 'How government works',
    title: 'Does government work better than before 2014?',
    cover: { figure: 'scores', rows: ['Government Effectiveness', 'Voice and Accountability'], caption: 'World Bank scores, from 0 to 100' },
    short: 'In some ways. India’s scores rose for services and stability. The score for people’s say in government fell, and the rule of law slipped a little.',
    parts: [
      {
        finding: 'G3',
        title: 'Did India’s scores do as well as in similar countries?',
        answer: 'Yes, on four of six scores India did at least as well as the typical similar country. On the other two it did worse.',
        text: 'The World Bank scores countries from 0 to 100, using many surveys and expert reports. A higher score is better.',
        figures: [
          { key: 'scores', title: 'India’s average score' },
          { key: 'changes', title: 'How much the average changed', note: '“Typical” is the middle of China, Indonesia, Viet Nam, Bangladesh, Brazil and South Africa.' },
        ],
        rule: 'Yes needs India’s change to be at least as good as the typical country’s on four of the six scores.',
        caution: 'These scores are built from opinions and carry a wide margin of error. From 2014 to 2024, only the fall in Voice and Accountability is larger than that margin. The World Bank also revises past scores.',
      },
      {
        finding: 'G1',
        title: 'Are courts and offices catching up?',
        answer: 'Yes, on two of the three things we checked. We could not check the third.',
        text: 'A smaller share of judges’ posts is empty, and fewer appeals are waiting at the Central Information Commission, which handles right to information cases.',
        figures: [{ key: 'vacancies' }],
        rule: 'Yes needs two of three to improve: empty judges’ posts, waiting information appeals and empty police posts.',
        caution: 'For the police, we could not find newer figures that count the same posts.',
      },
    ],
    limits: [
      'How a person is treated in an office, a court or a police station.',
      'How long court cases take.',
      'State governments, which run the police.',
    ],
    measures: ['homicides', 'women-in-parliament'],
  },
  {
    id: 'air',
    topic: 'Air',
    title: 'Did the air get cleaner after 2014?',
    cover: { figure: 'dust', rows: ['Fine dust in the air'], caption: 'Micrograms in a cubic metre' },
    short: 'No. The average person breathed slightly more fine dust in 2023 than in 2014.',
    parts: [
      {
        finding: 'R1',
        title: 'Do people breathe less fine dust?',
        answer: 'No, the air did not get cleaner. Fine dust rose slightly, while it fell in the typical similar country.',
        text: 'Fine dust is so small that it goes deep into the lungs, and it is linked to heart and lung disease. The World Health Organization advises no more than 5 micrograms in a cubic metre of air, averaged over a year.',
        figures: [
          { key: 'dust', note: 'Micrograms (µg) in a cubic metre of air, averaged over the year and weighted by where people live.' },
          { key: 'countries', title: 'Compared with other countries', note: 'A minus sign means that the air got cleaner.' },
        ],
        rule: 'Yes needs fine dust to be no higher than in 2014, and India to do at least as well as the typical country of the six.',
        caution: 'The figure moves up and down from year to year, so a small change between two years is weak evidence of a trend.',
      },
    ],
    limits: [
      'The air in your town. This is an average for the whole country.',
      'Readings from India’s own monitoring stations. These are estimates that combine satellites, monitors and models.',
      'What caused the dust.',
    ],
    measures: ['air-pollution', 'carbon', 'clean-cooking'],
  },
]

export const UNANSWERED = {
  id: 'unanswered',
  topic: 'What we could not answer',
  title: 'Which questions could we not answer?',
  short: 'These have no fair answer yet, because figures are missing or cannot be compared.',
  questions: {
    E9: {
      question: 'Did everyone gain from economic growth?',
      missing: 'The survey of family spending was redesigned, so its results before and after cannot be compared. The newest count of people who are poor in several ways is from 2019-21.',
      measure: 'poverty',
    },
    S1: {
      question: 'Did the rural jobs scheme give work to everyone who asked, and pay on time?',
      missing: 'Nearly every home that was recorded as asking was offered work. But there is no full yearly record of unpaid bills, so we cannot tell whether the scheme had enough money.',
    },
    S2: {
      question: 'Did farm income support reach the farmers it was meant for?',
      missing: 'The government publishes how many people were paid. It does not publish how many were eligible in each state.',
    },
    S3: {
      question: 'Did health cards lead to hospital care in every state?',
      missing: 'The published totals mix three groups of people with different rules, so states cannot be compared fairly.',
    },
    D1: {
      question: 'Do surveys of homes agree with what government schemes report?',
      missing: 'The two count different things. A scheme may count connections, for example, while the survey asks what a family mostly uses.',
      measure: 'electricity',
    },
    D2: {
      question: 'Are children and women better fed?',
      missing: 'Fewer children are too short for their age. But the newest survey left out anaemia, which was getting worse, so the picture is not complete.',
      measure: 'child-stunting',
    },
    D3a: {
      question: 'Do more children stay in school than in 2014?',
      missing: 'We could not find a figure for 2014-15 that was counted in the same way as today’s.',
      measure: 'school-retention',
    },
    D3b: {
      question: 'Do schools have better facilities than in 2014?',
      missing: 'We know how many schools have electricity, toilets and internet today, but not from a matching count in 2014-15.',
      measure: 'school-internet',
    },
    G2: {
      question: 'Does Parliament examine new laws as carefully as before?',
      missing: 'Fewer bills now go to committees. But we do not have full counts of sitting days and ordinances for each term, and the present Lok Sabha has not finished its term.',
    },
  },
}
