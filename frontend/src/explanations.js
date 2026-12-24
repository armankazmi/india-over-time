// Sentences about the newest months, written from the data so that a refresh updates them.

export function describePrices(rows) {
  const combined = rows.filter((row) => row.sector === 'Combined')
  const date = combined.reduce((latest, row) => (row.date > latest ? row.date : latest), '')
  const month = combined.filter((row) => row.date === date)
  const general = month.find((row) => row.division === 'CPI (General)')
  const divisions = month
    .filter((row) => row !== general && row.inflation_yoy != null)
    .sort((a, b) => b.inflation_yoy - a.inflation_yoy)
  const reading = (row) => `${row.division.toLowerCase()}, at ${row.index.toFixed(2)} and ${row.inflation_yoy.toFixed(2)} per cent`
  return `The general index reads ${general.index.toFixed(2)} in ${general.month} ${general.year}, `
    + `${general.inflation_yoy.toFixed(2)} per cent above ${general.month} ${general.year - 1}. `
    + `Of the twelve divisions, the fastest-rising is ${reading(divisions[0])}. `
    + `The slowest is ${reading(divisions.at(-1))}.`
}
