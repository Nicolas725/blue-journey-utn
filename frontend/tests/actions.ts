import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

import { requests } from './server'

/** Elige un Oyente en el Selector, cuando la lista ya cargó. */
export async function chooseListener(name: string) {
  const user = userEvent.setup()
  await screen.findByRole('option', { name })
  await user.selectOptions(screen.getByRole('combobox', { name: 'Oyente' }), name)
  return user
}

/** La pestaña de una vista. */
export const tab = (name: string) => screen.getByRole('button', { name })

/** El panel de Co-Work. */
export const panel = async () => within(await screen.findByRole('complementary', { name: 'Co-Work' }))

/** La casilla que selecciona un álbum. */
export const select = (title: string) => screen.findByRole('checkbox', { name: `Seleccionar ${title}` })

/** Los pedidos que la webapp mandó a esa ruta. */
export const sentTo = (path: string) => requests.filter((request) => new URL(request.url).pathname === path)
