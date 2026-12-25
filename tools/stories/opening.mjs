/**
 * What the brief asks a preview to show, in one take: the opening flight, taken over without a jump; the same stretch of
 * water at dusk, midnight and dawn; the clock turned back; and the film once more from where it was left.
 */
export default async (film) => {
  const { page } = film
  await film.open()
  await film.run(13)
  await film.drag([700, 300], [520, 330], 2.6, 0)
  await film.run(1.6)
  await film.drag([560, 320], [690, 286], 2.2, 0)
  await film.run(1.4)
  const tape = page.getByRole('slider', { name: /Time/u })
  /** Winds the tape by hand to an hour after noon, the way a visitor does. */
  const wind = async (hours, seconds) => {
    const box = await tape.boundingBox()
    const now = await page.evaluate(() => (window.mad.clock.ms / 3600000 - 6 - 12) % 24)
    const x = (h) => box.x + (box.width * h) / 24
    const y = box.y + box.height - 10
    await film.drag([x(now), y], [x(hours), y], seconds, 0.4)
    await film.run(2)
  }
  await wind(12, 3)
  await wind(18.55, 3)
  await wind(5.2, 4)
  film.log(JSON.stringify(await film.state()))
  await film.press(page.getByRole('button', { name: 'Film', exact: true }))
  await film.run(7)
}
