/** A phone held upright: the film, a finger that takes the camera, the tape, and a place from the list. Run with --touch --w 430 --h 932 --dpr 2. */
export default async (film) => {
  const { page } = film
  await film.open()
  await film.run(9)
  await film.drag([300, 380], [130, 400], 2, 0)
  await film.run(1.5)
  const tape = page.getByRole('slider', { name: /Time/u })
  const box = await tape.boundingBox()
  await film.drag([box.x + box.width * 0.5, box.y + box.height - 14], [box.x + box.width * 0.2, box.y + box.height - 14], 3, 0.3)
  await film.run(2)
  await film.press(page.getByRole('button', { name: 'Places', exact: true }))
  await film.run(1.2)
  await film.press(page.getByRole('button', { name: /^Beale Street/u }).first())
  await film.run(8)
}
