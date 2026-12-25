// Timers in a hidden tab are slowed down; a worker's timers are slowed less.
setInterval(() => postMessage(0), 200);
