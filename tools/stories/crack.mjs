/** Cause and effect: the bridge is closed on 11 May 2021, the boats wait, the other bridge fills up, and one key brings tonight back. */
export default async (film) => {
  const { page } = film
  await film.open('#')
  await film.run(3)
  await film.press(page.getByRole('button', { name: 'Scenarios', exact: true }))
  await film.run(1.2)
  await film.press(page.getByRole('dialog', { name: 'Scenarios' }).getByRole('button', { name: /The crack/u }))
  await film.run(12)
  await film.drag([700, 330], [560, 300], 2.5, 0)
  await film.run(3)
  await film.press(page.getByRole('button', { name: 'Back to tonight' }))
  await film.run(4)
}
