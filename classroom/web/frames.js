// Reads camera pictures in a worker. A <video> can stand still while its tab is
// in the background, this keeps going. Pictures go to the page and nowhere else.
const EVERY_MS = 120;
let track = null;
let reader = null;

onmessage = async ({ data }) => {
  if (data === 'stop') {
    track?.stop();
    await reader?.cancel().catch(() => {});
    close();
    return;
  }
  track = data.track ?? null;
  // Chrome opens the stream in the page, Safari only here in the worker.
  const readable = data.readable ?? new MediaStreamTrackProcessor({ track }).readable;
  reader = readable.getReader();
  let last = 0;
  for (;;) {
    const { done, value: frame } = await reader.read();
    if (done) return;
    const now = performance.now();
    if (now - last >= EVERY_MS) {
      last = now;
      const picture = await createImageBitmap(frame).catch(() => null);
      if (picture) postMessage(picture, [picture]);
    }
    frame.close();
  }
};
