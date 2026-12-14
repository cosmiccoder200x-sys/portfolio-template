(() => {
  const container = document.querySelector("[data-articles]");
  if (!container) return;

  const featured = container.dataset.articles === "featured";
  const status = container.querySelector("[data-article-status]");
  const grid = container.querySelector("[data-article-grid]");
  const filters = container.querySelector(".article-filters");
  const search = container.querySelector("[data-article-search]");
  const selectors = [...container.querySelectorAll("[data-article-filter]")];
  const dateFormat = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: "UTC" });

  function element(tag, className, text) {
    const node = document.createElement(tag);
    node.className = className;
    if (text) node.textContent = text;
    return node;
  }

  function externalURL(value) {
    try {
      const url = new URL(value);
      if (["http:", "https:"].includes(url.protocol) && !url.username && !url.password) return url.href;
    } catch {
      return null;
    }
    return null;
  }

  function card(article) {
    const url = externalURL(article.url);
    const node = element("article", "article-card");
    node.id = article.slug;
    const cover = element("div", "article-cover");
    cover.append(element("span", "article-cover-mark", "S.P. / WRITING"));
    const thumbnail = externalURL(article.thumbnail);
    if (thumbnail) {
      const img = element("img", "article-thumbnail");
      img.alt = "";
      img.loading = "lazy";
      img.referrerPolicy = "no-referrer";
      img.addEventListener("error", () => img.remove(), { once: true });
      img.src = thumbnail;
      cover.append(img);
    }
    cover.setAttribute("aria-hidden", "true");
    const body = element("div", "article-card-body");
    const meta = element("div", "article-meta");
    const time = element("time", "article-date", dateFormat.format(new Date(article.published)));
    time.dateTime = article.published;
    meta.append(element("span", "article-platform", article.platform), time);
    if (article.category) meta.append(element("span", "article-category", article.category));
    const heading = element(featured ? "h3" : "h2", "article-title");
    const link = element("a", "article-link", article.title);
    link.href = url;
    link.rel = "external";
    heading.append(link);
    body.append(meta, heading, element("p", "article-description", article.description));
    if (article.tags.length) {
      const list = element("ul", "article-tags");
      list.setAttribute("aria-label", "Tags");
      for (const tag of article.tags) list.append(element("li", "article-tag", tag));
      body.append(list);
    }
    node.append(cover, body);
    return node;
  }

  function showArticles(articles) {
    const query = search?.value.trim().toLowerCase() || "";
    const matches = articles.filter((article) => {
      const content = [article.title, article.description, article.category, article.platform, ...article.tags];
      return query.split(/\s+/).every((word) => content.some((value) => value?.toLowerCase().includes(word)))
        && selectors.every(({ dataset, value }) => {
          const field = article[dataset.articleFilter];
          return !value || (Array.isArray(field) ? field.includes(value) : field === value);
        });
    });
    const visible = featured ? matches.filter(({ featured }) => featured).slice(0, 3) : matches;
    grid.replaceChildren(...visible.map(card));
    status.hidden = featured && visible.length > 0;
    if (featured) status.textContent = "No featured articles yet.";
    else if (!articles.length) status.textContent = "No articles have been published yet.";
    else if (!visible.length) status.textContent = "No articles match your filters.";
    else status.textContent = `${visible.length} ${visible.length === 1 ? "article" : "articles"}`;
  }

  async function load() {
    try {
      const response = await fetch(container.dataset.source);
      if (!response.ok) throw new Error(`Catalog returned ${response.status}`);
      const articles = (await response.json()).filter((item) => externalURL(item.url))
        .sort((a, b) => b.published.localeCompare(a.published) || a.slug.localeCompare(b.slug));
      for (const select of selectors) {
        const options = new Set(articles.flatMap((article) => article[select.dataset.articleFilter] || []));
        for (const value of [...options].sort((a, b) => a.localeCompare(b))) {
          const option = element("option", "", value);
          option.value = value;
          select.append(option);
        }
        select.addEventListener("change", () => showArticles(articles));
      }
      if (filters && articles.length) {
        filters.hidden = false;
        search.addEventListener("input", () => showArticles(articles));
        container.querySelector("[data-article-clear]").addEventListener("click", () => {
          search.value = "";
          for (const select of selectors) select.value = "";
          showArticles(articles);
          search.focus();
        });
      }
      showArticles(articles);
    } catch (error) {
      status.textContent = "Articles could not load. Please refresh to try again.";
      console.error("Article catalog could not load", error);
    }
  }

  load();
})();
