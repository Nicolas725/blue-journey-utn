import { spawnSync } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, describe, expect, test } from 'vitest'

const frontendDir = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const biomeBin = join(frontendDir, 'node_modules', '@biomejs', 'biome', 'bin', 'biome')

const tempDirs: string[] = []

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop()
    if (dir) rmSync(dir, { recursive: true, force: true })
  }
})

function lintSnippet(code: string, ext = 'tsx') {
  const dir = mkdtempSync(join(tmpdir(), 'blue-journey-lint-'))
  tempDirs.push(dir)
  const file = join(dir, `snippet.${ext}`)
  writeFileSync(file, code, 'utf8')
  return spawnSync(process.execPath, [biomeBin, 'lint', '--config-path', frontendDir, file], {
    cwd: frontendDir,
    encoding: 'utf8',
  })
}

describe('regla GritQL no-expression-use-effect', () => {
  test('rechaza useEffect con cuerpo de expresión y lista de dependencias (regresión b22c88b)', () => {
    const result = lintSnippet(`import { useEffect, useRef } from 'react'

export function Example({ firstNewId }: { firstNewId?: string }) {
  const firstNew = useRef<HTMLLIElement>(null)
  useEffect(() => firstNew.current?.scrollIntoView({ block: 'center' }), [firstNewId])
  return <li ref={firstNew}>{firstNewId}</li>
}
`)
    expect(result.status).not.toBe(0)
    expect(`${result.stdout}\n${result.stderr}`).toContain('No uses cuerpo de expresión en useEffect')
  })

  test('rechaza useEffect con cuerpo de expresión sin lista de dependencias', () => {
    const result = lintSnippet(`import { useEffect } from 'react'

export function Example() {
  useEffect(() => console.info('mounted'))
  return null
}
`)
    expect(result.status).not.toBe(0)
    expect(`${result.stdout}\n${result.stderr}`).toContain('No uses cuerpo de expresión en useEffect')
  })

  test('rechaza useEffect con objeto literal entre paréntesis como cuerpo de expresión', () => {
    const result = lintSnippet(`import { useEffect } from 'react'

export function Example() {
  useEffect(() => ({ a: 1 }), [])
  return null
}
`)
    expect(result.status).not.toBe(0)
    expect(`${result.stdout}\n${result.stderr}`).toContain('No uses cuerpo de expresión en useEffect')
  })

  test('rechaza React.useEffect con cuerpo de expresión', () => {
    const result = lintSnippet(`import * as React from 'react'

export function Example() {
  React.useEffect(() => console.info('mounted'), [])
  return null
}
`)
    expect(result.status).not.toBe(0)
    expect(`${result.stdout}\n${result.stderr}`).toContain('No uses cuerpo de expresión en useEffect')
  })

  test('acepta useEffect con cuerpo en bloque y lista de dependencias', () => {
    const result = lintSnippet(`import { useEffect, useRef } from 'react'

export function Example({ firstNewId }: { firstNewId?: string }) {
  const firstNew = useRef<HTMLLIElement>(null)
  useEffect(() => {
    if (firstNewId) firstNew.current?.scrollIntoView({ block: 'center' })
  }, [firstNewId])
  return <li ref={firstNew}>{firstNewId}</li>
}
`)
    expect(result.status).toBe(0)
  })

  test('acepta useEffect con bloque vacío y bloque multilínea sin dependencias', () => {
    const result = lintSnippet(`import { useEffect } from 'react'

export function Example() {
  useEffect(() => {}, [])
  useEffect(() => {
    console.info('a')
    console.info('b')
  })
  return null
}
`)
    expect(result.status).toBe(0)
  })
})
