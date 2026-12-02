// now what this will do is that to turn the last 2.56 sec of phone readings into exactly 128 readings for the /predict endpoint

/* soo why this is needed:
- we trained the model on MotionSense = 50 readings per sec, wdnws of 128 readings 2.56 sec
- but phones in the browser give ~60 per sec n not even evenly spaced from hwat we saw this on Sensors page
- so i make 128 time points 20 ms apart which is = 50 per sec n for each one i take the reading close in time
- this is called "nearest neighbour resampling".. this is much simpler than interpolation n good enough for 50 vs 60 Hz
- this follows same idea as the resampling we did in task 2 of the sensor data analysis
*/

export const WINDOW_SIZE = 128
// ms between 2 points at 50 per sec
const STEP_MS = 20

// readings = list of readings from sensors.js 
// gives back null if there are not enough readings yet
export function makeWindow(readings) {
  if (readings.length < 64) return null

  const end = readings[readings.length - 1].time
  const start = end - (WINDOW_SIZE - 1) * STEP_MS

  // not enough history yet for less than 2.56 sec
  if (readings[0].time > start + 100) return null

  const result = { lx: [], ly: [], lz: [], gx: [], gy: [], gz: [] }
  let j = 0
  for (let i = 0; i < WINDOW_SIZE; i++) {
    const t = start + i * STEP_MS
    // walking forward to the reading closest to time t 
    // this list is sorted by time so j only moves forward
    while (j < readings.length - 1 && Math.abs(readings[j + 1].time - t) <= Math.abs(readings[j].time - t)) {
      j = j + 1
    }
    const r = readings[j]
    result.lx.push(r.lx)
    result.ly.push(r.ly)
    result.lz.push(r.lz)
    result.gx.push(r.gx)
    result.gy.push(r.gy)
    result.gz.push(r.gz)
  }
  return result
}
