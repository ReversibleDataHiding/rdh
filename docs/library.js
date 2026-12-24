const search = document.querySelector("#paper-query");
const topic = document.querySelector("#paper-topic");
const code = document.querySelector("#paper-code");
const papers = [...document.querySelectorAll(".rdh-paper")];
for (const name of [...new Set(papers.map(p => p.dataset.topic))].sort())
  topic.add(new Option(name, name));

function filter() {
  const words = search.value.toLowerCase().trim().split(/\s+/);
  let count = 0;
  for (const paper of papers) {
    const content = paper.textContent.toLowerCase();
    paper.hidden = (topic.value && topic.value !== paper.dataset.topic) ||
      (code.checked && !paper.hasAttribute("data-code")) ||
      !words.every(word => content.includes(word));
    if (!paper.hidden) count++;
  }
  document.querySelector("#paper-count").textContent = count
    ? `${count} of ${papers.length} papers` : "No matches. Clear a filter to see more.";
}

const controls = document.querySelector(".paper-tools");
controls.hidden = false;
controls.addEventListener("input", filter);
filter();
