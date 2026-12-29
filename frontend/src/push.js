import { api } from './api.js';

function localId(userId) { return 'agroshift-push-' + userId; }
function keyBytes(value) {
  const text = value.replaceAll('-', '+').replaceAll('_', '/');
  return Uint8Array.from(atob(text + '='.repeat((4 - text.length % 4) % 4)), (character) => character.charCodeAt(0));
}
export async function enablePush(userId, publicKey) {
  if (!('Notification' in window) || !('serviceWorker' in navigator) || !('PushManager' in window)) {
    throw new Error('This browser cannot receive web push reminders.');
  }
  const permission = await Notification.requestPermission();
  if (permission !== 'granted') throw new Error('Notification permission was not granted.');
  await navigator.serviceWorker.register('/sw.js');
  const registration = await navigator.serviceWorker.ready;
  const previous = await registration.pushManager.getSubscription();
  const subscription = previous || await registration.pushManager.subscribe({
    userVisibleOnly: true, applicationServerKey: keyBytes(publicKey),
  });
  try {
    const saved = await api('/push-subscriptions', { method: 'POST', body: subscription.toJSON() });
    localStorage.setItem(localId(userId), saved.id);
  } catch (error) {
    if (!previous) await subscription.unsubscribe();
    throw error;
  }
}
export function enabledPush(userId) { return !!localStorage.getItem(localId(userId)); }
export async function disablePush(userId) {
  const id = localStorage.getItem(localId(userId));
  if (!id) return;
  try {
    await api('/push-subscriptions/' + id, { method: 'DELETE' });
  } catch (error) {
    if (error.status !== 404) throw error;
  }
  const registration = await navigator.serviceWorker?.getRegistration();
  const subscription = await registration?.pushManager.getSubscription();
  await subscription?.unsubscribe();
  localStorage.removeItem(localId(userId));
}
