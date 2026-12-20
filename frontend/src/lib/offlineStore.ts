import type { HazardLogRecord } from '../types';

const DB_NAME = 'sentinel_vru_offline_db';
const DB_VERSION = 1;
const STORE_HAZARDS = 'hazards_cache';

function openDB(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_HAZARDS)) {
        db.createObjectStore(STORE_HAZARDS, { keyPath: 'id' });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

export async function cacheHazardsOffline(hazards: HazardLogRecord[]): Promise<void> {
  try {
    const db = await openDB();
    const tx = db.transaction(STORE_HAZARDS, 'readwrite');
    const store = tx.objectStore(STORE_HAZARDS);
    for (const h of hazards) {
      store.put(h);
    }
    await new Promise<void>((res, rej) => {
      tx.oncomplete = () => res();
      tx.onerror = () => rej(tx.error);
    });
    db.close();
  } catch {
    // Graceful no-op in restricted browsing modes
  }
}

export async function readCachedHazards(): Promise<HazardLogRecord[]> {
  try {
    const db = await openDB();
    const tx = db.transaction(STORE_HAZARDS, 'readonly');
    const req = tx.objectStore(STORE_HAZARDS).getAll();
    const rows = await new Promise<HazardLogRecord[]>((res, rej) => {
      req.onsuccess = () => res((req.result as HazardLogRecord[]) || []);
      req.onerror = () => rej(req.error);
    });
    db.close();
    return rows.sort((a, b) => (b.timestamp > a.timestamp ? 1 : -1));
  } catch {
    return [];
  }
}
