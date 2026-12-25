/** The file on Colossus: from the list of places to Paul R. Lowry Road, and through the dates on which it was built. */
export default async (film) => {
  const { page } = film
  await film.open()
  await film.run(2)
  await film.press(page.getByRole('button', { name: 'Places', exact: true }))
  await film.run(1)
  const file = page.getByRole('button', { name: 'The file on Colossus 1' })
  await file.scrollIntoViewIfNeeded()
  await film.run(0.6)
  await film.press(file)
  await film.run(9)
  const after = page.getByRole('dialog', { name: 'Colossus' }).getByRole('button', { name: 'Event before' })
  for (let i = 0; i < 6 && (await after.isEnabled()); i++) {
    await film.press(after)
    await film.run(2.4)
  }
}
