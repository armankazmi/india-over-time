// The words of the Method page. It describes what the site does today, so change it
// when that changes.

export const METHOD = {
  title: 'How this site works',
  lead: 'We take figures from official publishers and well-known surveys, check them, and explain them in plain words.',
  steps: [
    ['We collect the figures', 'They come straight from the publisher, not from news reports or other websites. We keep the source, the period and the date we read each one.'],
    ['We check them', 'Automatic tests look for figures without a source, a unit or a date. A person reviews the changes before they go on the site.'],
    ['We put them in words', 'Each figure answers an everyday question. The page of each measure also shows the exact figure, how it is worked out and what it cannot tell you.'],
    ['We keep them up to date', 'A program looks for new figures twice a week. When a publisher corrects an old figure, we replace ours and keep a public record of the change.'],
  ],
  reading: [
    ['“About 81 out of 100”', 'Percentages are written as people or rupees out of 100. “About” means the figure was rounded. The exact figure is shown beside it.'],
    ['An empty year or state', 'The publisher has no figure for it. We leave it empty and do not guess.'],
    ['A split line', 'The way of measuring changed, so figures on the two sides should not be compared.'],
    ['A forecast', 'Forecasts appear only on the World page. They are shaded and marked.'],
    ['Figures for other countries', 'These come from the World Bank and the IMF, which adjust figures so that countries can be compared. They can differ from India’s own.'],
  ],
  never: [
    'We do not estimate a missing figure.',
    'We do not say who caused a change. A figure shows what happened, not why.',
    'We do not add everything up into one score for a state, a country or a government.',
  ],
}

// `sources` lists the names used in the prepared data. A test fails if one is missing here.
export const PUBLISHERS = [
  {
    name: 'Ministry of Statistics and Programme Implementation',
    url: 'https://www.mospi.gov.in',
    what: 'Growth, prices, factory output, jobs, pay and family spending',
    sources: ['Ministry of Statistics and Programme Implementation'],
  },
  {
    name: 'Reserve Bank of India',
    url: 'https://www.rbi.org.in',
    what: 'Foreign money held, bank loans, digital payments and farm pay',
    sources: ['Reserve Bank of India', 'Labour Bureau, published by the Reserve Bank of India'],
  },
  {
    name: 'Union Budget',
    url: 'https://www.indiabudget.gov.in',
    what: 'What the central government spends, earns and owes',
    sources: ['Union Budget'],
  },
  {
    name: 'Goods and Services Tax Network',
    url: 'https://www.gst.gov.in',
    what: 'GST collected',
    sources: ['Goods and Services Tax Network'],
  },
  {
    name: 'Registrar General of India',
    url: 'https://censusindia.gov.in',
    what: 'Births, deaths and how long people live',
    sources: ['Registrar General of India, Sample Registration System'],
  },
  {
    name: 'Health ministry and its institutes',
    url: 'https://www.mohfw.gov.in',
    what: 'Health, nutrition, homes and health spending, including the National Family Health Survey',
    sources: ['National Family Health Survey', 'National Health Accounts', 'National Health Authority, answer in Parliament'],
  },
  {
    name: 'Ministry of Education',
    url: 'https://udiseplus.gov.in',
    what: 'Schools and pupils',
    sources: ['Ministry of Education, UDISE+'],
  },
  {
    name: 'Ministry of Agriculture',
    url: 'https://agriwelfare.gov.in',
    what: 'Payments to farmers',
    sources: ['Ministry of Agriculture, answer in Parliament'],
  },
  {
    name: 'NITI Aayog',
    url: 'https://www.niti.gov.in',
    what: 'Poverty in health, schooling and living conditions',
    sources: ['NITI Aayog'],
  },
  {
    name: 'ASER Centre',
    url: 'https://asercentre.org',
    what: 'Whether children in villages can read',
    sources: ['ASER Centre'],
  },
  {
    name: 'World Bank',
    url: 'https://data.worldbank.org',
    what: 'Long records for India and figures for other countries',
    sources: ['World Bank, World Development Indicators', 'World Bank, Worldwide Governance Indicators'],
  },
  {
    name: 'International Monetary Fund',
    url: 'https://www.imf.org/en/Data',
    what: 'Government debt, trade and forecasts for each country',
    sources: ['IMF World Economic Outlook', 'IMF Public Finances in Modern History Database (Dec 2025)'],
  },
]

export const STUDY_METHOD = {
  lead: 'The study asks one thing: what changed in India after 2014? It is separate from the rest of the site, because it draws conclusions from the figures.',
  steps: [
    'Where a record is long enough, we compare the average of the ten years before 2014 with the average of the ten years after.',
    'Many records are too short for that. We then compare the oldest and newest figures that were measured in the same way, and say so if both come after 2014.',
    'A fixed rule decides each answer, and the chapter shows the rule.',
    'If the figures cannot answer a question fairly, we say so and list it.',
  ],
  answers: {
    Supported: 'The figures meet the rule.',
    'Partially supported': 'They meet only part of the rule.',
    'Broadly unchanged': 'The change is too small to count.',
    'Not supported': 'They do not meet the rule.',
  },
  confidence: [
    ['High', 'At least two separate kinds of source agree.'],
    ['Medium', 'There is only one kind of source to go by.'],
    ['Low', 'The way of measuring changed between the two periods.'],
  ],
}
