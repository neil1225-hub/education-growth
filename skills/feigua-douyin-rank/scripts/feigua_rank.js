// feigua_rank.js
// 飞瓜数据抖音公开榜单抓取器
// 无需 API Key，基于 dy.feigua.cn/rank/ 公开 SEO 页面
// 支持 5 类榜单：fans / growing / bluev / tag / area
// 支持 41 个分类 + 日榜/月榜
// 仅依赖 Node.js 22+ 内置 fetch，无需 npm install

const usage = `飞瓜抖音榜单抓取器

用法:
  node feigua_rank.js --type=<type> --cat=<cat> [--region=<region>] [--period=<period>] --date=<dateStr> [--save=<file>]

参数:
  --type      榜单类型: fans(涨粉) / growing(成长) / bluev(蓝V) / tag(行业) / area(地区)  [必填]
  --cat       分类 ID，如 13=教育校园、3=亲子、21=母婴、0=全部                          [非 area 必填]
  --region    省份 ID，仅 type=area 时使用，如 13=福建、44=河北、11=北京                 [area 必填]
              注意：area 模式只支持"全省全部"组合（cat 固定为 0），因为 cat≠0 的地区榜数据是 JS 异步加载、HTML 抓不到。
  --period    时间维度: day(日榜) / month(月榜)                                            [默认 day]
  --date      日期: 日榜用 YYYYMMDD(如 20260729)，月榜用 YYYYMM(如 202607)                [必填]
  --save      输出到文件路径；不指定则输出到 stdout

示例:
  node feigua_rank.js --type=fans --cat=13 --date=20260729
  node feigua_rank.js --type=fans --cat=13 --period=month --date=202607
  node feigua_rank.js --type=bluev --cat=13 --date=20260729
  node feigua_rank.js --type=tag --cat=13 --date=20260729
  node feigua_rank.js --type=area --region=13 --date=20260729         # 福建省全部达人
  node feigua_rank.js --type=area --region=44 --date=20260729         # 河北省全部达人
  node feigua_rank.js --type=fans --cat=13 --date=20260729 --save=fans_edu_20260729.json

输出: JSON 对象 { url, page_title, fetched_at, count, records[] }
      records[i] = { rank, name, avatar, trend, detail_url, cells[] }

trend 取值: upN(上升N位) / downN(下降N位) / new(新进榜) / steady(保持) / unknown
`;

const args = process.argv.slice(2);
function getArg(name) {
  const a = args.find(x => x.startsWith(`--${name}=`));
  return a ? a.slice(name.length + 3) : null;
}

const type = getArg('type');
const cat = getArg('cat');
const region = getArg('region');
const period = getArg('period') || 'day';
const date = getArg('date');
const save = getArg('save');

if (!type || !date) {
  console.error(usage);
  process.exit(1);
}
if (type === 'area') {
  if (region === null) {
    console.error('type=area 必须提供 --region=<省ID>（如 13=福建、44=河北、11=北京、35=福建、44=广东 等，详见 references/categories.md）');
    console.error('注意：area 模式只支持"全省全部"组合（cat 固定为 0），无法按二级分类筛选。');
    process.exit(1);
  }
} else {
  if (cat === null) {
    console.error(`type=${type} 必须提供 --cat=<分类ID>（如 13=教育校园、3=亲子、21=母婴、0=全部）`);
    process.exit(1);
  }
}

// 构造 URL
// 注意：area 模式路径是 /rank/area/{region}/{cat}/... ，且只有 cat=0 能 SSR 渲染
let url;
if (type === 'area') {
  url = `https://dy.feigua.cn/rank/area/${region}/0/${period}/${date}.html`;
} else {
  url = `https://dy.feigua.cn/rank/${type}/${cat}/${period}/${date}.html`;
}

// 趋势解析：从包含 trend 标记的 HTML 片段提取
// 实际 HTML 形如:
//   up:   <em class="rank-trend rank-trend-up"><i ...></i>1</em>
//   down: <em class="rank-trend rank-trend-down"><i ...></i>2</em>
//   new:  <em class="rank-trend rank-trend-new">NEW</em>
//   steady:<em class="rank-trend">--</em>
function parseTrend(html) {
  if (/rank-trend-new/i.test(html)) return 'new';
  const up = html.match(/rank-trend-up[^<]*<i[^>]*><\/i>\s*(\d+)/i);
  if (up) return `up${up[1]}`;
  const down = html.match(/rank-trend-down[^<]*<i[^>]*><\/i>\s*(\d+)/i);
  if (down) return `down${down[1]}`;
  // steady: em class="rank-trend"（无 -up/-down/-new 后缀）且内容是 "--"
  const steady = html.match(/<em class="rank-trend">[^<]*--/i);
  if (steady) return 'steady';
  // 兜底：如果有 rank-trend 类但未识别
  if (/rank-trend/i.test(html)) return 'unknown';
  // 行业榜/地区榜 第一个 td 不含 trend 标记
  return 'none';
}

// 从一个 <tr> HTML 块解析出一条记录
function parseTr(trHtml) {
  // 排名：取 <span class="rank..."> 后到第一个 < 标签之前的数字
  const rankMatch = trHtml.match(/<span class="rank[^"]*">[^<]*?(\d+)/i);
  const rank = rankMatch ? parseInt(rankMatch[1], 10) : null;

  // 趋势：在第一个 td 内
  const firstTdMatch = trHtml.match(/<td[^>]*>([\s\S]*?)<\/td>/i);
  const trend = firstTdMatch ? parseTrend(firstTdMatch[1]) : 'none';

  // 头像
  const avatarMatch = trHtml.match(/<img[^>]+src="([^"]+)"/i);
  const avatar = avatarMatch ? avatarMatch[1] : null;

  // 名字（在 person-publicnum 的 td 内的 span 里）
  const nameMatch = trHtml.match(/person-publicnum[\s\S]*?<span[^>]*>([^<]+)<\/span>/i);
  const name = nameMatch ? nameMatch[1].trim() : null;

  // 详情链接
  const detailMatch = trHtml.match(/href="(\/bloggeropen\/[A-Z0-9]+)"/i);
  const detail_url = detailMatch ? `https://dy.feigua.cn${detailMatch[1]}` : null;

  // 提取所有 <td> 单元格的纯文本，过滤掉含 rank/person-publicnum/btns-unified 的 td
  const cells = [];
  const tdRegex = /<td[^>]*>([\s\S]*?)<\/td>/gi;
  let m;
  while ((m = tdRegex.exec(trHtml)) !== null) {
    const tdFull = m[0];
    // 跳过含排名 trend 的 td（含 rank span）
    if (/<span class="rank/i.test(tdFull)) continue;
    // 跳过含达人名 td（person-publicnum）
    if (/person-publicnum/i.test(tdFull)) continue;
    // 跳过含详情按钮 td
    if (/btns-unified/i.test(tdFull)) continue;
    // 取纯文本
    let text = m[1]
      .replace(/<[^>]+>/g, '')
      .replace(/&nbsp;/g, ' ')
      .replace(/&amp;/g, '&')
      .replace(/&lt;/g, '<')
      .replace(/&gt;/g, '>')
      .trim();
    if (text) cells.push(text);
  }

  return { rank, name, avatar, trend, detail_url, cells };
}

async function main() {
  let html;
  try {
    const resp = await fetch(url, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Language': 'zh-CN,zh;q=0.9',
      },
      redirect: 'follow',
    });
    if (!resp.ok) {
      console.error(`HTTP ${resp.status} for ${url}`);
      process.exit(2);
    }
    html = await resp.text();
  } catch (e) {
    console.error(`Fetch error: ${e.message}`);
    process.exit(3);
  }

  // 检测 404 / 登录墙
  if (html.includes('页面飞走了') || />\s*404\s*</.test(html)) {
    console.error(`飞瓜返回 404（页面飞走了），URL: ${url}`);
    console.error('可能原因：周榜不可用 / 日期格式错 / 分类 ID 错 / region ID 错');
    process.exit(4);
  }
  if (html.length < 5000) {
    console.error(`页面过短 (${html.length} bytes)，可能被登录墙拦截：${url}`);
    process.exit(5);
  }

  // 提取页面 title
  const titleMatch = html.match(/<title>([^<]+)<\/title>/i);
  const page_title = titleMatch ? titleMatch[1].trim() : null;

  // 提取数据 tbody
  // 涨粉榜用 id="js-blogger-container"，其他榜用普通 <tbody>
  let tbodyMatch = html.match(/<tbody[^>]*id="js-blogger-container"[^>]*>([\s\S]*?)<\/tbody>/i);
  if (!tbodyMatch) {
    tbodyMatch = html.match(/<tbody[^>]*>([\s\S]*?)<\/tbody>/i);
  }
  if (!tbodyMatch) {
    console.error(`未找到数据 tbody，页面结构可能变化：${url}`);
    process.exit(6);
  }
  const tbodyContent = tbodyMatch[1];

  // 切分所有 <tr>
  const trRegex = /<tr[\s>][\s\S]*?<\/tr>/gi;
  const records = [];
  let trm;
  while ((trm = trRegex.exec(tbodyContent)) !== null) {
    const trHtml = trm[0];
    // 跳过表头：必须含 rank span
    if (!/<span class="rank/i.test(trHtml)) continue;
    const rec = parseTr(trHtml);
    if (rec.rank !== null && rec.name) {
      records.push(rec);
    }
  }

  const fetched_at = new Date().toISOString();
  const output = {
    url,
    page_title,
    fetched_at,
    count: records.length,
    records,
  };

  const jsonStr = JSON.stringify(output, null, 2);
  if (save) {
    const fs = require('fs');
    fs.writeFileSync(save, jsonStr, 'utf8');
    console.error(`✓ 抓取完成: ${records.length} 条记录 → ${save}`);
    console.error(`  URL: ${url}`);
    console.error(`  Title: ${page_title}`);
  } else {
    console.log(jsonStr);
  }
}

main().catch(e => {
  console.error(`Unhandled error: ${e.stack || e.message}`);
  process.exit(99);
});
