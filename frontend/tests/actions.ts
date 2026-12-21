import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

/** Elige un Oyente en el Selector, cuando la lista ya cargó. */
export async function chooseListener(name: string) {
  const user = userEvent.setup()
  await screen.findByRole('option', { name })
  await user.selectOptions(screen.getByRole('combobox', { name: 'Oyente' }), name)
  return user
}

/** La pestaña de una vista. */
export const tab = (name: string) => screen.getByRole('button', { name })
