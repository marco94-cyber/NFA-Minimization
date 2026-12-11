import { openDB } from 'idb'
import type { NFA } from './types'

const DB_NAME = 'interactive-nfa-minimizer'
const STORE = 'automata'

async function db() {
  return openDB(DB_NAME, 1, {
    upgrade(database) {
      if (!database.objectStoreNames.contains(STORE)) database.createObjectStore(STORE, { keyPath: 'id' })
    }
  })
}

export async function saveNFA(nfa: NFA) {
  const database = await db()
  await database.put(STORE, nfa)
}

export async function listSavedNFAs(): Promise<NFA[]> {
  const database = await db()
  return database.getAll(STORE)
}

export async function deleteNFA(id: string) {
  const database = await db()
  await database.delete(STORE, id)
}
