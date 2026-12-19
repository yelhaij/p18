/* Réseau P18 — interface React.
   React et Babel sont chargés depuis static/vendor : ce fichier se modifie puis se recharge dans le navigateur,
   sans installation ni compilation. L'API REST (FastAPI) est appelée avec fetch. */
const { useState, useEffect, useCallback, useRef } = React;

/* ---------- Accès à l’API ---------- */
async function api(path, options = {}) {
  const res = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  let data = null;
  try { data = await res.json(); } catch { /* réponse sans corps */ }
  if (!res.ok) {
    const detail = data && data.detail;
    const message = typeof detail === "string" ? detail
      : Array.isArray(detail) ? detail.map((d) => d.msg).join(", ")
      : `Erreur ${res.status}`;
    throw new Error(message);
  }
  return data;
}
const send = (path, body, method = "POST") => api(path, { method, body: body ? JSON.stringify(body) : undefined });

/* ---------- Utilitaires ---------- */
const initials = (name) =>
  (name || "?").trim().split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?";

function hue(id) {
  let h = 0;
  for (const c of String(id || "")) h = (h * 31 + c.charCodeAt(0)) % 360;
  return h;
}

function timeAgo(iso) {
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return "";
  const s = Math.max(1, Math.round((Date.now() - ts) / 1000));
  if (s < 60) return "à l’instant";
  if (s < 3600) return `il y a ${Math.round(s / 60)} min`;
  if (s < 86400) return `il y a ${Math.round(s / 3600)} h`;
  return `il y a ${Math.round(s / 86400)} j`;
}

const plural = (n, one, many) => `${n} ${n > 1 ? many : one}`;

function Icon({ name, size = 18 }) {
  const paths = {
    network: (
      <>
        <circle cx="6" cy="18" r="3" />
        <circle cx="18" cy="6" r="3" />
        <circle cx="18" cy="18" r="3" />
        <path d="M8.6 16.4 15.4 7.6M9 18h6" />
      </>
    ),
    feed: (
      <>
        <path d="M4 6h16M4 12h16M4 18h10" />
      </>
    ),
    discover: (
      <>
        <circle cx="12" cy="12" r="9" />
        <polygon points="15.5 8.5 13.5 13.5 8.5 15.5 10.5 10.5 15.5 8.5" />
      </>
    ),
    stats: (
      <>
        <path d="M5 20V10M12 20V4M19 20v-7" />
      </>
    ),
    plus: <path d="M12 5v14M5 12h14" />,
    pin: (
      <>
        <path d="M12 21s-6-5.3-6-10a6 6 0 1 1 12 0c0 4.7-6 10-6 10z" />
        <circle cx="12" cy="11" r="2" />
      </>
    ),
    heart: <path d="M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z" />,
    comment: <path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z" />,
    trash: (
      <>
        <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />
      </>
    ),
    users: (
      <>
        <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
        <circle cx="9" cy="7" r="4" />
        <path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
      </>
    ),
    sparkles: (
      <>
        <path d="M12 3l1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8L12 3z" />
        <path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z" />
      </>
    ),
    hash: <path d="M5 9h14M5 15h14M10 3L8 21M16 3l-2 18" />,
    route: (
      <>
        <circle cx="6" cy="19" r="3" />
        <circle cx="18" cy="5" r="3" />
        <path d="M12 19h4.5a3.5 3.5 0 0 0 0-7h-8a3.5 3.5 0 0 1 0-7H15" />
      </>
    ),
    post: (
      <>
        <rect x="3" y="4" width="18" height="16" rx="2" />
        <path d="M7 9h10M7 13h7" />
      </>
    ),
    link: (
      <>
        <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" />
        <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
      </>
    ),
    check: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M8.5 12.5l2.5 2.5 4.5-5" />
      </>
    ),
    alert: (
      <>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 8v5M12 16h.01" />
      </>
    ),
  };
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      {paths[name]}
    </svg>
  );
}

function Avatar({ user, size = 36, ring = false }) {
  const name = user.name || user.id;
  return (
    <span
      className={"avatar" + (ring ? " avatar-ring" : "")}
      style={{ "--size": size + "px", "--hue": hue(user.id) }}
      title={name}
    >
      {initials(name)}
    </span>
  );
}

/* ---------- Application ---------- */
function App() {
  const [users, setUsers] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [meId, setMeId] = useState(() => { try { return localStorage.getItem("p18.me"); } catch { return null; } });
  const [view, setView] = useState("feed");
  const [tick, setTick] = useState(0); // augmente pour recharger le fil et les suggestions
  const [notice, setNotice] = useState(null);
  const [creating, setCreating] = useState(false);

  const say = useCallback((text, kind = "error") => setNotice({ text, kind }), []);
  const bump = useCallback(() => setTick((t) => t + 1), []);

  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(() => setNotice(null), 5000);
    return () => clearTimeout(t);
  }, [notice]);

  const loadUsers = useCallback(
    () => api("/users").then(setUsers).catch((e) => say(e.message)).finally(() => setLoaded(true)),
    [say]
  );
  useEffect(() => { loadUsers(); }, [loadUsers]);

  const me = users.find((u) => u.id === meId) || users.find((u) => u.id === "u1") || users[0];
  useEffect(() => {
    if (me) { try { localStorage.setItem("p18.me", me.id); } catch { /* stockage indisponible */ } }
  }, [me && me.id]);

  const follow = (target) =>
    send(`/users/${me.id}/follow/${target.id}`)
      .then(() => { say(`Vous suivez maintenant ${target.name}.`, "ok"); bump(); })
      .catch((e) => say(e.message));

  const unfollow = (target) =>
    send(`/users/${me.id}/follow/${target.id}`, null, "DELETE")
      .then(() => { say(`Vous ne suivez plus ${target.name}.`, "ok"); bump(); })
      .catch((e) => say(e.message));

  const navItems = [
    ["feed", "Fil", "feed"],
    ["discover", "Découvrir", "discover"],
    ["stats", "Statistiques", "stats"],
  ];

  return (
    <>
      <header className="header">
        <div className="header-in">
          <div className="logo">
            <span className="logo-mark"><Icon name="network" size={18} /></span>
            <span>Réseau P18</span>
          </div>

          <nav className="tabs" aria-label="Navigation principale">
            {navItems.map(([key, label, icon]) => (
              <button
                key={key}
                className="tab"
                aria-current={view === key ? "page" : undefined}
                onClick={() => setView(key)}
              >
                <Icon name={icon} size={18} />
                <span>{label}</span>
              </button>
            ))}
          </nav>

          <div className="header-right">
            {me && (
              <label className="switch">
                <span className="sr-only">Compte actif</span>
                <Avatar user={me} size={28} />
                <select value={me.id} onChange={(e) => setMeId(e.target.value)} aria-label="Compte actif">
                  {users.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
                </select>
              </label>
            )}
            <button className="btn btn-sm" onClick={() => setCreating(true)}>
              <Icon name="plus" size={16} />
              <span className="hide-sm">Nouveau compte</span>
            </button>
          </div>
        </div>
      </header>

      <div className="page">
        <aside className="col-left">
          {me && <ProfileCard me={me} tick={tick} onUnfollow={unfollow} />}
        </aside>

        {view === "feed" && (
          <>
            <main className="col-main">
              <div className="page-head">
                <h1>Fil d’actualité</h1>
                <p>Publications des comptes que vous suivez et les vôtres.</p>
              </div>
              {!me && loaded && (
                <div className="card empty">
                  <Icon name="users" size={28} />
                  <p>Aucun compte pour le moment. Lancez <code>python scripts/seed.py</code> ou créez un compte.</p>
                </div>
              )}
              {me && <FeedView me={me} tick={tick} bump={bump} say={say} />}
            </main>

            <aside className="col-right">
              {me && <FeedSidebar me={me} tick={tick} onFollow={follow} onSeeAll={() => setView("discover")} />}
            </aside>
          </>
        )}

        {view === "discover" && (
          <main className="col-main col-wide">
            <div className="page-head">
              <h1>Découvrir</h1>
              <p>Trouvez le plus court chemin entre deux comptes et explorez les recommandations Neo4j.</p>
            </div>
            {!me && loaded && (
              <div className="card empty">
                <Icon name="discover" size={28} />
                <p>Créez un premier compte pour explorer les recommandations.</p>
              </div>
            )}
            {me && (
              <>
                <PathFinder me={me} users={users} say={say} />
                <DiscoverGrid me={me} tick={tick} onFollow={follow} />
              </>
            )}
          </main>
        )}

        {view === "stats" && (
          <main className="col-main col-wide">
            <div className="page-head">
              <h1>Statistiques</h1>
              <p>Indicateurs en direct croisant MongoDB et le graphe Neo4j.</p>
            </div>
            <StatsView say={say} tick={tick} />
          </main>
        )}
      </div>

      {notice && (
        <div className={"toast" + (notice.kind === "error" ? " error" : "")} role="status">
          <Icon name={notice.kind === "error" ? "alert" : "check"} size={18} />
          <span>{notice.text}</span>
        </div>
      )}

      <NewAccount
        open={creating}
        onClose={() => setCreating(false)}
        say={say}
        onCreated={(id) => { setMeId(id); loadUsers(); bump(); }}
      />
    </>
  );
}

/* ---------- Profil du compte actif (Neo4j) ---------- */
function ProfileCard({ me, tick, onUnfollow }) {
  const [p, setP] = useState(null);
  const [showFollowing, setShowFollowing] = useState(false);
  const [followingList, setFollowingList] = useState([]);

  useEffect(() => {
    setShowFollowing(false);
    api(`/users/${me.id}`).then(setP).catch(() => setP(null));
  }, [me.id, tick]);

  useEffect(() => {
    if (!showFollowing) return;
    api(`/users/${me.id}/following`).then(setFollowingList).catch(() => setFollowingList([]));
  }, [showFollowing, me.id, tick]);

  if (!p) return null;
  return (
    <section className="card profile" aria-label="Profil actif">
      <div className="cover">
        <svg viewBox="0 0 280 84" preserveAspectRatio="none" aria-hidden="true">
          <circle cx="46" cy="24" r="34" fill="none" stroke="#fff" strokeWidth="1.5" />
          <circle cx="235" cy="60" r="46" fill="none" stroke="#fff" strokeWidth="1.5" />
          <path d="M12 72 Q 110 12, 268 48" fill="none" stroke="#fff" strokeWidth="1.5" />
        </svg>
      </div>
      <div className="profile-body">
        <div className="profile-top">
          <Avatar user={me} size={62} ring />
          <div>
            <div className="profile-name">{p.name}</div>
            <div className="place"><Icon name="pin" size={14} />{p.city}</div>
          </div>
        </div>

        <div className="counts">
          <div>
            <strong>{p.following}</strong>
            <span>{p.following > 1 ? "abonnements" : "abonnement"}</span>
          </div>
          <div>
            <strong>{p.followers}</strong>
            <span>{p.followers > 1 ? "abonnés" : "abonné"}</span>
          </div>
        </div>

        {p.interests.length > 0 && (
          <div className="chips">
            {p.interests.map((i) => <span key={i} className="chip">{i}</span>)}
          </div>
        )}

        {p.following > 0 && (
          <button className="btn btn-sm btn-line" onClick={() => setShowFollowing((v) => !v)}>
            {showFollowing ? "Masquer mes abonnements" : "Gérer mes abonnements"}
          </button>
        )}

        {showFollowing && followingList.length > 0 && (
          <ul className="side-list">
            {followingList.map((u) => (
              <li key={u.id} className="sugg" style={{ padding: "10px 0" }}>
                <div className="sugg-head">
                  <Avatar user={u} size={30} />
                  <div className="sugg-id">
                    <strong>{u.name}</strong>
                    <span className="muted">{u.city}</span>
                  </div>
                  <button className="btn btn-sm btn-line" onClick={() => onUnfollow(u)}>Retirer</button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

/* ---------- Fil d’actualité (MongoDB + Neo4j) ---------- */
const PAGE = 15;

function FeedView({ me, tick, bump, say }) {
  const [posts, setPosts] = useState(null);
  const [more, setMore] = useState(false);

  const load = useCallback((skip) =>
    api(`/feed/${me.id}?skip=${skip}&limit=${PAGE}`)
      .then((rows) => {
        setPosts((prev) => (skip ? [...(prev || []), ...rows] : rows));
        setMore(rows.length === PAGE);
      })
      .catch((e) => { say(e.message); setPosts((prev) => prev || []); }),
  [me.id, say]);

  useEffect(() => { setPosts(null); load(0); }, [load, tick]);

  const patch = (id, change) => setPosts((list) => list.map((p) => (p.id === id ? { ...p, ...change(p) } : p)));

  const like = (p) =>
    send(`/posts/${p.id}/like`, { user_id: me.id })
      .then((r) => patch(p.id, (cur) => ({
        likes: r.likes,
        liked_by: r.liked
          ? (cur.liked_by.includes(me.id) ? cur.liked_by : [...cur.liked_by, me.id])
          : cur.liked_by.filter((u) => u !== me.id),
      })))
      .catch((e) => say(e.message));

  const comment = (p, text) =>
    send(`/posts/${p.id}/comments`, { user_id: me.id, text })
      .then(() => {
        patch(p.id, (cur) => ({
          comments: [...cur.comments, { user_id: me.id, user_name: me.name, text, date: new Date().toISOString() }],
        }));
        return true;
      })
      .catch((e) => { say(e.message); return false; });

  const remove = (p) => {
    if (!window.confirm("Supprimer cette publication ?")) return;
    send(`/posts/${p.id}`, null, "DELETE")
      .then(() => {
        setPosts((list) => list.filter((x) => x.id !== p.id));
        say("Publication supprimée.", "ok");
      })
      .catch((e) => say(e.message));
  };

  return (
    <>
      <Composer me={me} say={say} onPublished={bump} />
      {posts === null && (
        <>
          {[0, 1, 2].map((i) => (
            <div key={i} className="card skeleton" aria-hidden="true">
              <div className="row">
                <i className="dot" />
                <div style={{ flex: 1, display: "grid", gap: 6 }}>
                  <i style={{ width: "38%" }} />
                  <i style={{ width: "22%" }} />
                </div>
              </div>
              <i style={{ width: "92%" }} />
              <i style={{ width: "68%" }} />
            </div>
          ))}
        </>
      )}
      {posts && posts.length === 0 && (
        <div className="card empty">
          <Icon name="post" size={28} />
          <p>Votre fil est vide. Publiez un message ou suivez des comptes dans « Suggestions ».</p>
        </div>
      )}
      {posts && posts.map((p) => (
        <PostItem key={p.id} p={p} me={me} onLike={like} onComment={comment} onDelete={remove} />
      ))}
      {more && (
        <button className="btn btn-line more" onClick={() => load(posts.length)}>
          Afficher plus de publications
        </button>
      )}
    </>
  );
}

function Composer({ me, onPublished, say }) {
  const [content, setContent] = useState("");
  const [tags, setTags] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = (e) => {
    e.preventDefault();
    if (!content.trim()) return;
    setBusy(true);
    send("/posts", { author_id: me.id, content, tags: tags.split(",").map((t) => t.trim()).filter(Boolean) })
      .then(() => { setContent(""); setTags(""); say("Publication ajoutée.", "ok"); onPublished(); })
      .catch((err) => say(err.message))
      .finally(() => setBusy(false));
  };

  return (
    <form className="card composer" onSubmit={submit}>
      <Avatar user={me} size={40} />
      <div className="composer-body">
        <textarea
          rows="2"
          maxLength="500"
          aria-label="Nouvelle publication"
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder={`Qu’avez-vous envie de partager, ${me.name.split(" ")[0]} ?`}
        />
        <div className="composer-row">
          <input
            type="text"
            className="field-input"
            aria-label="Tags, séparés par des virgules"
            placeholder="Tags : voyage, cuisine, tech"
            value={tags}
            onChange={(e) => setTags(e.target.value)}
          />
          <span className="counter">{content.length}/500</span>
          <button className="btn" disabled={busy || !content.trim()}>Publier</button>
        </div>
      </div>
    </form>
  );
}

function PostItem({ p, me, onLike, onComment, onDelete }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const liked = p.liked_by.includes(me.id);

  const submit = (e) => {
    e.preventDefault();
    if (!text.trim()) return;
    onComment(p, text.trim()).then((ok) => { if (ok) setText(""); });
  };

  return (
    <article className="card post">
      <div className="post-top">
        <Avatar user={{ id: p.author_id, name: p.author_name }} size={40} />
        <div className="post-who">
          <strong>{p.author_name}</strong>
          <span>{timeAgo(p.created_at)}</span>
        </div>
      </div>

      <p className="post-text">{p.content}</p>
      {p.tags.length > 0 && (
        <div className="tags">
          {p.tags.map((t) => <span key={t} className="tag">#{t}</span>)}
        </div>
      )}

      <div className="post-foot">
        <button className={"act" + (liked ? " on" : "")} aria-pressed={liked} onClick={() => onLike(p)}>
          <Icon name="heart" size={17} />
          <span>{plural(p.likes, "j’aime", "j’aime")}</span>
        </button>
        <button className="act" aria-expanded={open} onClick={() => setOpen(!open)}>
          <Icon name="comment" size={17} />
          <span>{plural(p.comments.length, "commentaire", "commentaires")}</span>
        </button>
        {p.author_id === me.id && (
          <button className="act danger" onClick={() => onDelete(p)}>
            <Icon name="trash" size={16} />
            <span>Supprimer</span>
          </button>
        )}
      </div>

      {open && (
        <div className="comments">
          {p.comments.map((c, i) => (
            <div key={i} className="comment">
              <Avatar user={{ id: c.user_id, name: c.user_name }} size={28} />
              <div className="comment-bubble">
                <strong>{c.user_name}</strong>
                {c.text}
                {c.date && <small>{timeAgo(c.date)}</small>}
              </div>
            </div>
          ))}
          <form className="comment-form" onSubmit={submit}>
            <input
              type="text"
              className="field-input"
              aria-label="Votre commentaire"
              placeholder="Écrire un commentaire…"
              maxLength="300"
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
            <button className="btn btn-sm" disabled={!text.trim()}>Commenter</button>
          </form>
        </div>
      )}
    </article>
  );
}

/* ---------- Recommandations (Neo4j) ---------- */
/* Le « fil » relie vous, l’ami en commun (s’il existe) et le compte suggéré.
   Trait plein : une connexion existe déjà. Trait pointillé : seuls les intérêts sont communs. */
function Thread({ me, via, target }) {
  const solid = via.length > 0;
  return (
    <div className={"thread" + (solid ? "" : " thread-dashed")} aria-hidden="true">
      <Avatar user={me} size={26} />
      <i />
      {solid && <><Avatar user={via[0]} size={26} /><i /></>}
      <Avatar user={target} size={26} />
    </div>
  );
}

function reasons(r) {
  const out = [];
  if (r.via.length) {
    const names = r.via.map((v) => v.name);
    const rest = names.length - 2;
    out.push(names.length <= 2
      ? `Suivi par ${names.join(" et ")}`
      : `Suivi par ${names.slice(0, 2).join(", ")} et ${rest} autre${rest > 1 ? "s" : ""}`);
  }
  if (r.interests.length) out.push(`Aime aussi ${r.interests.join(", ")}`);
  if (r.follows_me) out.push("Vous suit déjà");
  return out;
}

function FeedSidebar({ me, tick, onFollow, onSeeAll }) {
  const [rows, setRows] = useState(null);
  const [tags, setTags] = useState([]);

  useEffect(() => {
    api(`/recommendations/${me.id}?limit=4`).then(setRows).catch(() => setRows([]));
    api("/stats/tags").then(setTags).catch(() => setTags([]));
  }, [me.id, tick]);

  return (
    <>
      <section className="card side-card">
        <h2 className="card-title"><Icon name="sparkles" size={18} />Suggestions pour vous</h2>
        {rows === null && <p className="muted" style={{ paddingTop: 12 }}>Chargement…</p>}
        {rows && rows.length === 0 && <p className="muted" style={{ paddingTop: 12 }}>Aucune suggestion pour le moment.</p>}
        {rows && rows.length > 0 && (
          <ul className="side-list">
            {rows.map((r) => (
              <li key={r.id} className="sugg">
                <div className="sugg-head">
                  <Avatar user={r} size={36} />
                  <div className="sugg-id">
                    <strong>{r.name}</strong>
                    <span className="muted">{r.city}</span>
                  </div>
                  <button className="btn btn-sm btn-soft" onClick={() => onFollow(r)}>Suivre</button>
                </div>
                <Thread me={me} via={r.via} target={r} />
                <div className="sugg-why">
                  {reasons(r).map((t) => <span key={t}>{t}</span>)}
                </div>
              </li>
            ))}
          </ul>
        )}
        <button className="more-link" onClick={onSeeAll}>Voir toutes les suggestions</button>
      </section>

      {tags.length > 0 && (
        <section className="card side-card">
          <h2 className="card-title" style={{ marginBottom: 6 }}><Icon name="hash" size={18} />Tendances</h2>
          {tags.map((t) => (
            <div key={t.tag} className="trend">
              <span>#{t.tag}</span>
              <span>{plural(t.nb, "publication", "publications")}</span>
            </div>
          ))}
        </section>
      )}
    </>
  );
}

function DiscoverGrid({ me, tick, onFollow }) {
  const [rows, setRows] = useState(null);
  useEffect(() => {
    api(`/recommendations/${me.id}?limit=12`).then(setRows).catch(() => setRows([]));
  }, [me.id, tick]);

  if (rows === null) return <p className="muted">Chargement des suggestions…</p>;
  if (rows.length === 0) {
    return (
      <div className="card empty">
        <Icon name="sparkles" size={28} />
        <p>Aucune suggestion disponible pour ce compte.</p>
      </div>
    );
  }
  return (
    <div className="sugg-grid">
      {rows.map((r) => (
        <article key={r.id} className="card sugg-card">
          <div className="sugg-head">
            <Avatar user={r} size={42} />
            <div className="sugg-id">
              <strong>{r.name}</strong>
              <span className="muted">{r.city}</span>
            </div>
            <span className="score">Score {r.score}</span>
          </div>
          <Thread me={me} via={r.via} target={r} />
          <div className="sugg-why">
            {reasons(r).map((t) => <span key={t}>{t}</span>)}
          </div>
          {(r.interests.length > 0 || r.follows_me) && (
            <div className="chips">
              {r.follows_me && <span className="chip chip-accent">Vous suit</span>}
              {r.interests.map((i) => <span key={i} className="chip">{i}</span>)}
            </div>
          )}
          <div>
            <button className="btn btn-sm btn-soft" onClick={() => onFollow(r)}>Suivre</button>
          </div>
        </article>
      ))}
    </div>
  );
}

function PathFinder({ me, users, say }) {
  const [to, setTo] = useState("");
  const [result, setResult] = useState(null);
  const options = users.filter((u) => u.id !== me.id);

  useEffect(() => { setResult(null); setTo(""); }, [me.id]);

  const search = (e) => {
    e.preventDefault();
    if (!to) return;
    api(`/path/${me.id}/${to}`).then(setResult).catch((err) => say(err.message));
  };

  return (
    <section className="card finder">
      <h2 className="card-title"><Icon name="route" size={18} />Chemin le plus court</h2>
      <form className="path-form" onSubmit={search}>
        <label className="field">
          De
          <select disabled><option>{me.name}</option></select>
        </label>
        <label className="field">
          Vers
          <select value={to} onChange={(e) => setTo(e.target.value)}>
            <option value="">Choisir un compte</option>
            {options.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
          </select>
        </label>
        <button className="btn" disabled={!to}>Chercher</button>
      </form>
      {result && result.hops === null && <p className="muted">Aucun lien entre ces deux comptes.</p>}
      {result && result.hops !== null && (
        <>
          <div className="path">
            {result.path.map((n, i) => (
              <span key={n.id} className="path-step">
                {i > 0 && <i />}
                <Avatar user={n} size={30} />{n.name}
              </span>
            ))}
          </div>
          <p className="muted">{plural(result.hops, "saut", "sauts")}</p>
        </>
      )}
    </section>
  );
}

/* ---------- Statistiques (agrégations MongoDB et requêtes Neo4j) ---------- */
function StatsView({ say, tick }) {
  const [s, setS] = useState(null);
  useEffect(() => {
    Promise.all(["overview", "tags", "interests", "influencers", "commenters"].map((k) => api(`/stats/${k}`)))
      .then(([overview, tags, interests, influencers, commenters]) => setS({ overview, tags, interests, influencers, commenters }))
      .catch((e) => say(e.message));
  }, [tick, say]);

  if (!s) return <p className="muted">Chargement des statistiques…</p>;
  const o = s.overview;
  const kpis = [
    ["comptes", o.users, "users"],
    ["publications", o.posts, "post"],
    ["abonnements", o.follows, "link"],
    ["commentaires", o.comments, "comment"],
  ];
  return (
    <>
      <div className="kpis">
        {kpis.map(([label, n, icon]) => (
          <div key={label} className="card kpi">
            <span className="kpi-icon"><Icon name={icon} size={20} /></span>
            <strong>{n}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>
      <div className="lists">
        <BarList title="Tags les plus utilisés" source="MongoDB" rows={s.tags.map((r) => [r.tag, r.nb])} />
        <BarList title="Intérêts les plus partagés" source="Neo4j" rows={s.interests.map((r) => [r.name, r.nb])} />
        <BarList title="Comptes les plus suivis" source="Neo4j" rows={s.influencers.map((r) => [r.name, r.followers])} />
        <BarList title="Commentateurs les plus actifs" source="MongoDB" rows={s.commenters.map((r) => [r.name, r.nb])} />
      </div>
    </>
  );
}

function BarList({ title, source, rows }) {
  const max = Math.max(1, ...rows.map((r) => r[1]));
  return (
    <section className="card bars">
      <h2 className="card-title">{title}</h2>
      <p className="src">Source : {source}</p>
      {rows.length === 0 && <p className="muted">Pas encore de données.</p>}
      {rows.map(([name, n]) => (
        <div key={name} className="bar-row">
          <span className="name">{name}</span><strong>{n}</strong>
          <span className="bar"><b style={{ width: `${(n / max) * 100}%` }} /></span>
        </div>
      ))}
    </section>
  );
}

/* ---------- Création de compte ---------- */
function NewAccount({ open, onClose, onCreated, say }) {
  const ref = useRef(null);
  const [form, setForm] = useState({ name: "", city: "", interests: "" });
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);

  const submit = (e) => {
    e.preventDefault();
    send("/users", { name: form.name, city: form.city, interests: form.interests.split(",") })
      .then((r) => { say("Compte créé.", "ok"); setForm({ name: "", city: "", interests: "" }); onCreated(r.id); onClose(); })
      .catch((err) => say(err.message));
  };

  return (
    <dialog ref={ref} onClose={onClose}>
      <form onSubmit={submit}>
        <h2>Créer un compte</h2>
        <label className="field">Nom complet<input type="text" required minLength="2" value={form.name} onChange={set("name")} /></label>
        <label className="field">Ville<input type="text" required minLength="2" value={form.city} onChange={set("city")} /></label>
        <label className="field">Centres d’intérêt, séparés par des virgules
          <input type="text" placeholder="sport, cuisine, tech" value={form.interests} onChange={set("interests")} />
        </label>
        <div className="dialog-actions">
          <button type="button" className="btn btn-line" onClick={onClose}>Annuler</button>
          <button className="btn">Créer le compte</button>
        </div>
      </form>
    </dialog>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
