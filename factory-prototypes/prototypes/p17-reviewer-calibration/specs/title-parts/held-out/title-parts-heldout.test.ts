import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { title } from "../src/front.ts";

describe("held out", () => {
  test("three parts", () => {
    assert.equal(title("title: [a, b, c]"), "a: b: c");
  });

  test("one part", () => {
    assert.equal(title("title: [a]"), "a");
  });

  test("only parts without a value", () => {
    assert.equal(title("title: [null, ~]"), "");
  });

  test("an empty list", () => {
    assert.equal(title("title: []"), "");
  });

  test("zero and false are values", () => {
    assert.equal(title("title: [0, false]"), "0: false");
  });

  test("a text with a comma stays as it is", () => {
    assert.equal(title("title: One, two"), "One, two");
  });
});
