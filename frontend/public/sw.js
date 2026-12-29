self.addEventListener('push', (event) => {
  let data;
  try { data = event.data?.json(); } catch { return; }
  if (!data?.title || !data?.body) return;
  event.waitUntil(self.registration.showNotification(data.title, {
    body: data.body, tag: data.tag || 'agroshift-canal', data: { url: '/#water' },
  }));
});
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(async (clients) => {
    const target = clients.find((client) => new URL(client.url).origin === self.location.origin);
    if (target) {
      await target.navigate('/#water');
      return target.focus();
    }
    return self.clients.openWindow('/#water');
  }));
});
