/** Un taux sans décimale, à la française : 1234.5 devient « 1 235 ». */
export const formatRate = (value: number) => Math.round(value).toLocaleString('fr-FR')

/** « 2026-S46 » devient « S46 ». */
export const shortWeek = (week: string) => week.split('-').pop() ?? week
