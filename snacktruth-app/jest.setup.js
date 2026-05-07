// jest.setup.js
import "@testing-library/jest-dom";

// Polyfill TextEncoder/TextDecoder for react-router in Jest
import { TextEncoder, TextDecoder } from "util";
if (!global.TextEncoder) {
  global.TextEncoder = TextEncoder;
}
if (!global.TextDecoder) {
  // utf-8 default is fine for tests
  global.TextDecoder = TextDecoder;
}
