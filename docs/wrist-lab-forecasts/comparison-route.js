'use strict';

const comparisonGuideLinks = document.querySelectorAll(
  'a[href^="index.html"], a[href^="simple.html"], a[href^="technical.html"]',
);

function carryComparisonRoute(values) {
  const query = new URLSearchParams();
  for (const field of ['site', 'direction', 'gap', 'lead', 'measured', 'lines']) {
    if (values.has(field)) query.set(field, values.get(field));
  }
  for (const link of comparisonGuideLinks) {
    const target = new URL(link.href);
    target.search = query.toString();
    link.href = target;
  }
}

carryComparisonRoute(new URLSearchParams(location.search));
