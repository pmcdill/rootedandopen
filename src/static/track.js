// Counts a page view for /admin/stats. No cookies.
if (navigator.sendBeacon) navigator.sendBeacon("/api/track", location.pathname);
