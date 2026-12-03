
(function () {
    'use strict';

    if (window.__persianDigitsLoaded) return;
    window.__persianDigitsLoaded = true;

    /* ---------- Settings ---------- */
    var CONFIG = {
        // true: 500,000 -> ۵۰۰٬۰۰۰ (Persian thousands separator)
        convertThousandsSeparator: false,

        // Elements whose content must never be converted.
        // Add data-no-persian to any element you want to skip.
        skipSelector: 'script, style, noscript, textarea, input, code, pre, kbd, ' +
                      '[contenteditable="true"], [data-no-persian]',

        // Attributes that are converted (display text only)
        attributes: ['placeholder', 'title', 'aria-label', 'alt']
    };

    /* ---------- Core conversion ---------- */
    var DIGIT_TEST = /[0-9\u0660-\u0669]/;
    var DIGIT_ALL = /[0-9\u0660-\u0669]/g;
    var SEPARATOR = /([0-9\u06F0-\u06F9]),(?=[0-9\u06F0-\u06F9])/g;

    function toFa(value) {
        var s = String(value);
        if (!DIGIT_TEST.test(s)) return s;

        s = s.replace(DIGIT_ALL, function (d) {
            var c = d.charCodeAt(0);
            // 0-9 (48-57) or Arabic-Indic (1632-1641) -> Persian (1776-1785)
            return String.fromCharCode(c <= 57 ? c - 48 + 0x06F0 : c - 0x0660 + 0x06F0);
        });

        if (CONFIG.convertThousandsSeparator) {
            s = s.replace(SEPARATOR, '$1\u066C');
        }
        return s;
    }

    window.toPersianDigits = toFa;

    /* ---------- DOM text ---------- */
    function isSkipped(node) {
        var el = node.nodeType === 1 ? node : node.parentElement;
        return !el || (el.closest && el.closest(CONFIG.skipSelector));
    }

    function convertTextNode(node) {
        var v = node.nodeValue;
        if (v && DIGIT_TEST.test(v) && !isSkipped(node)) {
            var out = toFa(v);
            if (out !== v) node.nodeValue = out;
        }
    }

    function convertAttributes(el) {
        if (!el.getAttribute || isSkipped(el)) return;
        CONFIG.attributes.forEach(function (name) {
            var v = el.getAttribute(name);
            if (v && DIGIT_TEST.test(v)) {
                var out = toFa(v);
                if (out !== v) el.setAttribute(name, out);
            }
        });
    }

    function convertTree(root) {
        if (!root) return;

        if (root.nodeType === 3) {
            convertTextNode(root);
            return;
        }
        if (root.nodeType !== 1 && root.nodeType !== 9 && root.nodeType !== 11) return;

        var base = root.nodeType === 9 ? root.documentElement : root;
        if (base && base.nodeType === 1) {
            if (isSkipped(base)) return;
            convertAttributes(base);
        }

        var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
            acceptNode: function (n) {
                return DIGIT_TEST.test(n.nodeValue) && !isSkipped(n)
                    ? NodeFilter.FILTER_ACCEPT
                    : NodeFilter.FILTER_REJECT;
            }
        });

        var list = [];
        while (walker.nextNode()) list.push(walker.currentNode);
        list.forEach(convertTextNode);

        if (root.querySelectorAll) {
            var sel = CONFIG.attributes.map(function (a) { return '[' + a + ']'; }).join(',');
            root.querySelectorAll(sel).forEach(convertAttributes);
        }
    }

    /* ---------- Live updates ---------- */
    function observe() {
        var attrFilter = CONFIG.attributes;

        new MutationObserver(function (mutations) {
            mutations.forEach(function (m) {
                if (m.type === 'characterData') {
                    convertTextNode(m.target);
                } else if (m.type === 'attributes') {
                    convertAttributes(m.target);
                } else {
                    m.addedNodes.forEach(convertTree);
                }
            });
            // <title> may be changed by scripts
            if (DIGIT_TEST.test(document.title)) document.title = toFa(document.title);
        }).observe(document.documentElement, {
            childList: true,
            characterData: true,
            subtree: true,
            attributes: true,
            attributeFilter: attrFilter
        });
    }

    /* ---------- Canvas (Chart.js axes, tooltips, labels) ---------- */
    // Patched at prototype level, so every canvas is covered, whenever it is drawn.
    // measureText is patched too, so label widths match what is actually drawn.
    (function patchCanvas() {
        var proto = window.CanvasRenderingContext2D && window.CanvasRenderingContext2D.prototype;
        if (!proto) return;

        ['fillText', 'strokeText', 'measureText'].forEach(function (name) {
            var original = proto[name];
            if (typeof original !== 'function') return;

            proto[name] = function (text) {
                var args = arguments;
                if (DIGIT_TEST.test(String(text))) {
                    args = Array.prototype.slice.call(arguments);
                    args[0] = toFa(text);
                }
                return original.apply(this, args);
            };
        });
    })();

    /* ---------- Init ---------- */
    function init() {
        convertTree(document);
        if (DIGIT_TEST.test(document.title)) document.title = toFa(document.title);
        observe();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
