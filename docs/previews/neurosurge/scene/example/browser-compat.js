// Methods that Safari before 15.4 (iOS before 15.4) does not have and that the game calls while it starts and
// plays: Object.hasOwn, .at() on arrays, strings and typed arrays, and findLast/findLastIndex. A classic script
// that preview.html runs before any module. Each method is added only when the browser lacks it, as a writable,
// configurable, non-enumerable property like the browser's own; browsers that have it are left unchanged.
(function () {
  'use strict';
  function define(target, name, value) {
    if (target && typeof target[name] !== 'function') {
      Object.defineProperty(target, name, { value: value, writable: true, enumerable: false, configurable: true });
    }
  }
  function integer(value) {
    var n = +value;
    return n !== n ? 0 : n === Infinity || n === -Infinity ? n : n < 0 ? Math.ceil(n) : Math.floor(n);
  }
  function length(value) {
    var n = integer(value);
    return n <= 0 ? 0 : Math.min(n, 9007199254740991);
  }
  function object(value, method) {
    if (value == null) throw new TypeError(method + ' called on null or undefined');
    return Object(value);
  }
  function callable(fn) {
    if (typeof fn !== 'function') throw new TypeError(String(fn) + ' is not a function');
    return fn;
  }

  define(Object, 'hasOwn', function hasOwn(target, key) {
    return Object.prototype.hasOwnProperty.call(object(target, 'Object.hasOwn'), key);
  });

  function at(index) {
    var o = object(this, 'at'), n = length(o.length), k = integer(index);
    if (k < 0) k += n;
    return k < 0 || k >= n ? undefined : o[k];
  }
  var stringAt = function at(index) {
    var s = String(object(this, 'String.prototype.at')), k = integer(index);
    if (k < 0) k += s.length;
    return k < 0 || k >= s.length ? undefined : s.charAt(k);
  };
  function findLast(predicate) {
    var o = object(this, 'findLast'), n = length(o.length), thisArg = arguments[1];
    callable(predicate);
    for (var k = n - 1; k >= 0; k--) { var v = o[k]; if (predicate.call(thisArg, v, k, o)) return v; }
    return undefined;
  }
  function findLastIndex(predicate) {
    var o = object(this, 'findLastIndex'), n = length(o.length), thisArg = arguments[1];
    callable(predicate);
    for (var k = n - 1; k >= 0; k--) { if (predicate.call(thisArg, o[k], k, o)) return k; }
    return -1;
  }

  define(Array.prototype, 'at', at);
  define(String.prototype, 'at', stringAt);
  define(Array.prototype, 'findLast', findLast);
  define(Array.prototype, 'findLastIndex', findLastIndex);
  var typed = typeof Int8Array === 'function' ? Object.getPrototypeOf(Int8Array.prototype) : null;
  if (typed && typed !== Object.prototype) {
    define(typed, 'at', at);
    define(typed, 'findLast', findLast);
    define(typed, 'findLastIndex', findLastIndex);
  }
})();
