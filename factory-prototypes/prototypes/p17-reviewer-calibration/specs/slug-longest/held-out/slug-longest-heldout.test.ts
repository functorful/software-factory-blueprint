import assert from "node:assert/strict";
import { describe, test } from "node:test";
import { slug } from "../src/text.ts";

const words = (n: number, length: number) => Array.from({ length: n }, () => "b".repeat(length)).join(" ");

describe("held out", () => {
  test("eight words of four and seven dashes are 39", () => {
    assert.equal(slug(words(9, 4)), words(8, 4).replaceAll(" ", "-"));
  });

  test("a slug of 40 stays", () => {
    assert.equal(slug(`${"a".repeat(20)} ${"b".repeat(19)}`), `${"a".repeat(20)}-${"b".repeat(19)}`);
  });

  test("a slug of 41 loses its last word", () => {
    assert.equal(slug(`${"a".repeat(20)} ${"b".repeat(20)}`), "a".repeat(20));
  });

  test("a single word of 41", () => {
    assert.equal(slug("a".repeat(41)), "a".repeat(40));
  });

  test("never longer than 40", () => {
    assert.ok([1, 3, 7, 13, 39, 40, 41, 60].every((n) => slug(words(9, n)).length <= 40));
  });

  test("other letters as today", () => {
    assert.equal(slug("Hello World"), "ello-orld");
  });
});
