self.addEventListener('push', function (event) {
  var data = { title: 'Vendor Connect', body: 'You have a new job request', url: '/vendor/requests' };
  try { data = Object.assign(data, event.data.json()); } catch (e) {}
  event.waitUntil(self.registration.showNotification(data.title, {
    body: data.body, requireInteraction: true, vibrate: [400, 200, 400, 200, 400],
    tag: 'job-request', data: { url: data.url }
  }));
});
self.addEventListener('notificationclick', function (event) {
  event.notification.close();
  event.waitUntil(clients.openWindow(event.notification.data.url || '/vendor/requests'));
});
