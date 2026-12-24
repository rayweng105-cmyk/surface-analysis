// 登入（Firebase Auth）與雲端作答紀錄（Firestore）。
// index.html 提供 window.saSync；沒有網路或這個檔案載入失敗時，App 照常用本機紀錄。
import { initializeApp } from 'firebase/app';
import {
  getAuth, onAuthStateChanged, GoogleAuthProvider, signInWithPopup,
  signInWithEmailAndPassword, createUserWithEmailAndPassword,
  sendPasswordResetEmail, signOut,
} from 'firebase/auth';
import { getFirestore, doc, runTransaction, serverTimestamp } from 'firebase/firestore/lite';

const $ = id => document.getElementById(id);
const hook = window.saSync;

const ERR = {
  'auth/invalid-email': 'Email 格式不對。',
  'auth/missing-password': '請輸入密碼。',
  'auth/weak-password': '密碼至少要 6 個字元。',
  'auth/email-already-in-use': '這個 Email 已經註冊過了，請直接登入。',
  'auth/invalid-credential': 'Email 或密碼不對。',
  'auth/wrong-password': 'Email 或密碼不對。',
  'auth/user-not-found': '找不到這個帳號，可以先按「註冊新帳號」。',
  'auth/too-many-requests': '嘗試太多次了，請稍後再試。',
  'auth/popup-blocked': '登入視窗被擋住了，請改用 Email 登入。',
  'auth/popup-closed-by-user': '登入視窗被關掉了。',
  'auth/cancelled-popup-request': '登入視窗被關掉了。',
  'auth/unauthorized-domain': '這個網址還沒加到 Firebase 的授權網域。',
  'auth/operation-not-allowed': '這種登入方式還沒在 Firebase 開啟。',
  'auth/network-request-failed': '網路連線失敗，請稍後再試。',
};
const say = (t, bad) => { $('acMsg').textContent = t || ''; $('acMsg').classList.toggle('bad', !!bad); };

const app = initializeApp(window.FIREBASE_CONFIG);
const auth = getAuth(app);
const db = getFirestore(app);
const OFFLINE = '目前連不上雲端，紀錄先存在這台裝置，連線後會自動同步。';
let user = null, timer = 0, running = false, again = false;

// 在 transaction 裡讀雲端、逐題合併、再寫回，兩台裝置同時作答也不會互相蓋掉。
async function sync() {
  clearTimeout(timer);
  if (!user) return;
  if (!navigator.onLine) { hook.note(OFFLINE); return; }
  if (running) { again = true; return; }
  running = true;
  const uid = user.uid, ref = doc(db, 'users', uid, 'apps', 'surface-analysis');
  hook.note('正在同步…');
  try {
    const merged = await runTransaction(db, async tx => {
      const snap = await tx.get(ref);
      const cloud = snap.exists() ? snap.data().json : '';
      const m = hook.merge(cloud ? JSON.parse(cloud) : {}, hook.state());
      const json = JSON.stringify(m);
      if (json !== cloud) tx.set(ref, { json, updated: serverTimestamp() });
      return m;
    });
    if (user && user.uid === uid) { hook.apply(merged); hook.note('紀錄已存到你的帳號，換裝置登入也看得到。'); }
  } catch (e) {
    if (user && user.uid === uid) {
      hook.note(e.code === 'permission-denied'
        ? '雲端儲存還沒開通，紀錄先存在這台裝置。'
        : OFFLINE);
    }
  }
  running = false;
  if (again) { again = false; sync(); }
}
hook.onSave = () => { if (user) { clearTimeout(timer); timer = setTimeout(sync, 1200); } };
addEventListener('online', sync);
document.addEventListener('visibilitychange', sync);

onAuthStateChanged(auth, u => {
  user = u;
  hook.use(u ? u.uid : '');
  $('acIn').hidden = !!u; $('acOut').hidden = !u;
  $('acTitle').textContent = u ? '已登入，紀錄會存到帳號' : '登入，把紀錄存到帳號';
  $('acWho').textContent = u ? (u.email || u.displayName || '') : '';
  if (u) { $('acPw').value = ''; sync(); }
  else hook.note('');
});

const email = () => $('acEmail').value.trim(), pw = () => $('acPw').value;
const run = async (p, ok) => {
  say('處理中…');
  try { await p(); say(ok); } catch (e) { say(ERR[e.code] || '沒有成功（' + (e.code || e.message) + '）。', true); }
};
$('acGoogle').addEventListener('click', () => run(() => signInWithPopup(auth, new GoogleAuthProvider())));
$('acForm').addEventListener('submit', e => { e.preventDefault(); run(() => signInWithEmailAndPassword(auth, email(), pw())); });
$('acSignup').addEventListener('click', () => run(() => createUserWithEmailAndPassword(auth, email(), pw())));
$('acForgot').addEventListener('click', () => {
  if (!email()) { say('先在上面填 Email，再按「忘記密碼」。', true); return; }
  run(() => sendPasswordResetEmail(auth, email()), '如果這個 Email 有註冊，重設密碼的信會寄到信箱。');
});
$('acLogout').addEventListener('click', () => run(async () => { await sync(); await signOut(auth); }));
$('acct').hidden = false;
