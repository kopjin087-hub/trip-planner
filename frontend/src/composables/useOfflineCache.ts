/** IndexedDB 离线缓存 — 持久化行程到浏览器 */

import { ref } from 'vue'

const DB_NAME = 'trip_planner_cache'
const DB_VERSION = 1
const STORE_NAME = 'trips'

const isOnline = ref(navigator.onLine)

window.addEventListener('online', () => { isOnline.value = true })
window.addEventListener('offline', () => { isOnline.value = false })

function openDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION)
    req.onupgradeneeded = () => {
      const db = req.result
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'id' })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

export async function cacheTrip(trip: { id: string; [key: string]: any }): Promise<void> {
  try {
    const db = await openDB()
    const tx = db.transaction(STORE_NAME, 'readwrite')
    tx.objectStore(STORE_NAME).put({ ...trip, cachedAt: Date.now() })
  } catch (e) {
    console.warn('IndexedDB cache failed:', e)
  }
}

export async function getCachedTrips(): Promise<any[]> {
  try {
    const db = await openDB()
    return new Promise((resolve) => {
      const tx = db.transaction(STORE_NAME, 'readonly')
      const req = tx.objectStore(STORE_NAME).getAll()
      req.onsuccess = () => resolve(req.result.sort((a: any, b: any) => b.cachedAt - a.cachedAt))
      req.onerror = () => resolve([])
    })
  } catch { return [] }
}

export async function removeCachedTrip(id: string): Promise<void> {
  try {
    const db = await openDB()
    const tx = db.transaction(STORE_NAME, 'readwrite')
    tx.objectStore(STORE_NAME).delete(id)
  } catch { /* ignore */ }
}

export function useOfflineCache() {
  return { isOnline, cacheTrip, getCachedTrips, removeCachedTrip }
}
