---
layout: default
title: Abhik Ahuja - Photography
---
# Photography

<link rel="stylesheet" href="/assets/css/portfolio.css">
<link href="/assets/css/lightbox.css" rel="stylesheet" />
<script src="https://ajax.googleapis.com/ajax/libs/jquery/3.5.1/jquery.min.js"></script>
<script src="https://unpkg.com/masonry-layout@4/dist/masonry.pkgd.min.js"></script>
<script src="https://unpkg.com/imagesloaded@4/imagesloaded.pkgd.min.js"></script>

{% assign meta = site.data.photography_meta %}
{% assign featured = meta.featured_photos %}
{% assign group_order = meta.photography_order %}
{% assign sorted_photos = site.data.photography | sort: "taken_at" | reverse %}
{% assign years = sorted_photos | group_by: "year" %}

{% assign has_featured = false %}
{% if featured and featured.size > 0 %}
  {% for photo in sorted_photos %}
    {% assign photo_full_lc = photo.full | downcase | strip %}
    {% assign matched = false %}
    {% for rel in featured %}
      {% assign rel_clean = rel | strip %}
      {% if rel_clean contains "/assets/images/photography/" %}
        {% assign target_full = rel_clean %}
      {% else %}
        {% assign target_full = "/assets/images/photography/" | append: rel_clean %}
      {% endif %}
      {% assign target_full_lc = target_full | downcase %}
      {% if photo_full_lc == target_full_lc %}
        {% assign matched = true %}
      {% endif %}
    {% endfor %}
    {% if matched %}
      {% assign has_featured = true %}
      {% break %}
    {% endif %}
  {% endfor %}
{% endif %}

{% capture group_pills %}
  {% assign rendered_groups = "|" %}
  {% if group_order and group_order.size > 0 %}
    {% for raw_grp in group_order %}
      {% assign grp_key = raw_grp | downcase | strip %}
      {% assign grp_token = "|" | append: grp_key | append: "|" %}
      {% if grp_key != "" and grp_key != "thumbs" %}
        {% unless rendered_groups contains grp_token %}
          {% assign matched_label = "" %}
          {% for photo in sorted_photos %}
            {% assign p_key = photo.group | downcase | strip %}
            {% if p_key == grp_key %}
              {% assign matched_label = photo.group_title | default: photo.group %}
              {% break %}
            {% endif %}
          {% endfor %}
          {% if matched_label != "" %}
            {% assign rendered_groups = rendered_groups | append: grp_key | append: "|" %}
            {% if grp_key == "california" %}
              {% assign pill_label = "California ∖ Bay" %}
              <button type="button" class="filter-pill" data-filter="group:{{ grp_key }}" aria-label="California set minus Bay" aria-pressed="false">{{ pill_label }}</button>
            {% else %}
              <button type="button" class="filter-pill" data-filter="group:{{ grp_key }}" aria-pressed="false">{{ matched_label }}</button>
            {% endif %}
          {% endif %}
        {% endunless %}
      {% endif %}
    {% endfor %}
  {% endif %}
  {% for photo in sorted_photos %}
    {% assign grp_key = photo.group | downcase | strip %}
    {% assign grp_token = "|" | append: grp_key | append: "|" %}
    {% if grp_key != "" and grp_key != "thumbs" %}
      {% unless rendered_groups contains grp_token %}
        {% assign rendered_groups = rendered_groups | append: grp_key | append: "|" %}
        <button type="button" class="filter-pill" data-filter="group:{{ grp_key }}" aria-pressed="false">{{ photo.group_title | default: photo.group }}</button>
      {% endunless %}
    {% endif %}
  {% endfor %}
{% endcapture %}

<div class="filter-bar" role="toolbar" aria-label="Filter photos">
{% if has_featured %}
<button type="button" class="filter-pill is-active" data-filter="selected" aria-pressed="true">Selected</button>
{% endif %}
<button type="button" class="filter-pill{% unless has_featured %} is-active{% endunless %}" data-filter="all" aria-pressed="{% if has_featured %}false{% else %}true{% endif %}">All</button>
{{ group_pills }}
{% for yr in years %}
{% if yr.name != "" %}
<button type="button" class="filter-pill" data-filter="year:{{ yr.name }}" aria-pressed="false">{{ yr.name }}</button>
{% endif %}
{% endfor %}
</div>

<div id="photo-grid" class="grid js-masonry">
<div class="grid-sizer"></div>
{% for photo in sorted_photos %}
{% assign photo_full_lc = photo.full | downcase | strip %}
{% assign is_selected = false %}
{% if featured %}
  {% for rel in featured %}
    {% assign rel_clean = rel | strip %}
    {% if rel_clean contains "/assets/images/photography/" %}
      {% assign target_full = rel_clean %}
    {% else %}
      {% assign target_full = "/assets/images/photography/" | append: rel_clean %}
    {% endif %}
    {% assign target_full_lc = target_full | downcase %}
    {% if photo_full_lc == target_full_lc %}
      {% assign is_selected = true %}
    {% endif %}
  {% endfor %}
{% endif %}
<div class="grid-item" data-full="{{ photo.full | downcase }}" data-group="{{ photo.group | downcase }}" data-year="{{ photo.year }}" data-selected="{{ is_selected }}">
<a href="{{ photo.full }}" data-lightbox-group="portfolio" data-title="{{ photo.alt }}">
<img src="{{ photo.thumb }}" width="{{ photo.width }}" height="{{ photo.height }}" loading="eager" decoding="async" alt="{{ photo.alt }}">
</a>
</div>
{% endfor %}
</div>

<script>
$(function () {
  var pills = Array.prototype.slice.call(document.querySelectorAll('.filter-pill'));
  var gridEl = document.getElementById('photo-grid');
  if (!gridEl || !$.fn.masonry) return;

  var sizerEl = gridEl.querySelector('.grid-sizer');
  var items = Array.prototype.slice.call(gridEl.querySelectorAll('.grid-item'));
  var originalOrder = items.slice();

  var featuredOrder = [
    {% if featured %}
      {% for rel in featured %}
        {% assign rel_clean = rel | strip %}
        {% if rel_clean contains "/assets/images/photography/" %}
          {% assign target_full = rel_clean %}
        {% else %}
          {% assign target_full = "/assets/images/photography/" | append: rel_clean %}
        {% endif %}
        "{{ target_full | downcase | escape }}"{% unless forloop.last %},{% endunless %}
      {% endfor %}
    {% endif %}
  ];

  function normalizePath(val) {
    var s = (val || '').trim().toLowerCase();
    if (!s) return '';
    return s.indexOf('/assets/images/photography/') === 0
      ? s
      : '/assets/images/photography/' + s;
  }

  function orderItemsForFilter(filter) {
    var ordered;

    if (filter === 'selected' && featuredOrder.length > 0) {
      var rankMap = {};
      featuredOrder.forEach(function (p, idx) {
        rankMap[p] = idx;
      });

      ordered = originalOrder.slice().sort(function (a, b) {
        var aPath = normalizePath(a.dataset.full);
        var bPath = normalizePath(b.dataset.full);
        var aRank = Object.prototype.hasOwnProperty.call(rankMap, aPath) ? rankMap[aPath] : 999999;
        var bRank = Object.prototype.hasOwnProperty.call(rankMap, bPath) ? rankMap[bPath] : 999999;
        if (aRank !== bRank) return aRank - bRank;
        return originalOrder.indexOf(a) - originalOrder.indexOf(b);
      });
    } else {
      ordered = originalOrder.slice();
    }

    var frag = document.createDocumentFragment();
    ordered.forEach(function (el) {
      frag.appendChild(el);
    });
    if (sizerEl) {
      gridEl.appendChild(frag);
    } else {
      gridEl.appendChild(frag);
    }
    items = ordered;
  }

  function syncLightboxAlbum() {
    items.forEach(function (item) {
      var link = item.querySelector('a');
      if (!link) return;
      var group = link.getAttribute('data-lightbox-group') || 'portfolio';
      if (item.classList.contains('is-hidden')) {
        link.removeAttribute('data-lightbox');
      } else {
        link.setAttribute('data-lightbox', group);
      }
    });
  }

  var defaultFilter = {% if has_featured %}'selected'{% else %}'all'{% endif %};
  var activeFilter = defaultFilter;

  var $grid = $(gridEl).masonry({
    itemSelector: '.grid-item:not(.is-hidden)',
    columnWidth: '.grid-sizer',
    gutter: 0,
    fitWidth: false,
    percentPosition: true,
    transitionDuration: 0
  });

  var layoutTimer = null;
  var switchTimer = null;
  var isInitialFilter = true;

  function runLayoutNow(reload) {
    if (reload) {
      $grid.masonry('reloadItems');
    }
    $grid.masonry('layout');
  }

  function scheduleLayout(reload) {
    clearTimeout(layoutTimer);
    layoutTimer = setTimeout(function () {
      runLayoutNow(reload);
    }, 30);
  }

  function settleVisibleImages() {
    var visibleItems = items.filter(function (item) {
      return !item.classList.contains('is-hidden');
    });
    var promises = visibleItems.map(function (item) {
      var img = item.querySelector('img');
      if (!img) return Promise.resolve();
      if (img.complete && img.naturalHeight > 0) {
        return typeof img.decode === 'function' ? img.decode().catch(function () {}) : Promise.resolve();
      }
      return new Promise(function (resolve) {
        var done = function () {
          img.removeEventListener('load', done);
          img.removeEventListener('error', done);
          resolve();
        };
        img.addEventListener('load', done, { once: true });
        img.addEventListener('error', done, { once: true });
      });
    });

    Promise.all(promises).then(function () {
      requestAnimationFrame(function () {
        runLayoutNow(true);
      });
    });
  }

  function matchesFilter(item, filter) {
    if (!filter || filter === 'all') return true;
    if (filter === 'selected') return item.dataset.selected === 'true';
    if (filter.indexOf('group:') === 0) {
      return (item.dataset.group || '').trim().toLowerCase() === filter.slice(6).trim().toLowerCase();
    }
    if (filter.indexOf('year:') === 0) {
      return (item.dataset.year || '').trim() === filter.slice(5).trim();
    }
    return true;
  }

  function applyFilter(filter) {
    var nextFilter = filter || 'all';
    if (!isInitialFilter && nextFilter === activeFilter) return;
    activeFilter = nextFilter;

    pills.forEach(function (pill) {
      var active = pill.dataset.filter === activeFilter;
      pill.classList.toggle('is-active', active);
      pill.setAttribute('aria-pressed', String(active));
    });

    function commitItems() {
      orderItemsForFilter(activeFilter);

      items.forEach(function (item) {
        var match = matchesFilter(item, activeFilter);
        var wasHidden = item.classList.contains('is-hidden');
        item.classList.toggle('is-hidden', !match);
        item.classList.remove('is-revealing');
        if (match && wasHidden && !isInitialFilter) {
          void item.offsetWidth;
          item.classList.add('is-revealing');
        }
      });

      syncLightboxAlbum();
      runLayoutNow(true);
      settleVisibleImages();

      requestAnimationFrame(function () {
        requestAnimationFrame(function () {
          gridEl.classList.remove('is-switching');
        });
      });
      isInitialFilter = false;
    }

    clearTimeout(switchTimer);

    if (isInitialFilter) {
      commitItems();
      return;
    }

    gridEl.classList.add('is-switching');
    void gridEl.offsetWidth;
    switchTimer = setTimeout(commitItems, 140);
  }

  document.addEventListener('click', function (e) {
    var pill = e.target.closest('.filter-pill');
    if (!pill) return;
    e.preventDefault();
    applyFilter(pill.dataset.filter || 'all');
    if (window.matchMedia('(max-width: 700px)').matches) {
      pill.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
    }
  });

  applyFilter(defaultFilter);

  if (typeof $grid.imagesLoaded === 'function') {
    $grid.imagesLoaded().progress(function () {
      scheduleLayout(false);
    }).always(function () {
      runLayoutNow(true);
    });
  }

  window.addEventListener('load', function () {
    runLayoutNow(true);
  });
});
</script>
<script src="/assets/js/lightbox.js"></script>
<script>
  lightbox.option({
    'resizeDuration': 200,
    'imageFadeDuration': 300,
    'wrapAround': true
  })
</script>