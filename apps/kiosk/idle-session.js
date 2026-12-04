// Server deadlines remain authoritative. Only real visitor events renew them.
export class IdleSession {
  constructor({dialog, announcement, countdown, progress, fill, error, getSession, protectedWork, renew, expire}) {
    Object.assign(this, {dialog, announcement, countdown, progress, fill, error, getSession, protectedWork, requestRenewal:renew, expire});
    this.deadline = null;
    this.sessionKey = null;
    this.sequence = 0;
    this.pending = false;
    this.lastRenewal = -Infinity;
    this.reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
    this.reducedMotion.addEventListener('change', () => { this.stopProgress(); this.tick(); });
    this.onActivity = event => {
      if (!event.isTrusted) return;
      if (event.type === 'pointermove') {
        const point = `${event.clientX},${event.clientY}`;
        if (point === this.pointer) return;
        this.pointer = point;
      }
      void this.renew(false);
    };
    for (const type of ['pointermove','pointerdown','click','keydown','wheel','input','touchstart','touchmove']) {
      document.addEventListener(type, this.onActivity, {passive:true});
    }
    dialog.addEventListener('cancel', event => { event.preventDefault(); void this.renew(true); });
    document.addEventListener('visibilitychange', () => this.setExpiry(this.getSession()?.expires_at));
  }

  stopProgress() {
    if (this.progressAnimation) {
      this.fill.style.transform = getComputedStyle(this.fill).transform;
      this.progressAnimation.cancel();
      this.progressAnimation = null;
    }
    this.progressKey = null;
  }

  animateProgress(remaining, windowSeconds) {
    const ratio = Math.max(0, Math.min(1, remaining / (windowSeconds * 1000)));
    if (this.reducedMotion.matches) {
      this.stopProgress();
      this.fill.style.transform = `scaleX(${ratio})`;
      return;
    }
    const key = `${this.deadline}:${windowSeconds}`;
    if (this.progressKey === key) return;
    this.stopProgress();
    this.fill.style.transform = `scaleX(${ratio})`;
    this.progressAnimation = this.fill.animate(
      [{transform:`scaleX(${ratio})`}, {transform:'scaleX(0)'}],
      {duration:remaining, easing:'linear', fill:'forwards'}
    );
    this.progressKey = key;
  }

  close(immediate=false) {
    this.stopProgress();
    clearTimeout(this.closeTimer);
    if (!this.dialog.open) return;
    if (immediate || matchMedia('(prefers-reduced-motion: reduce)').matches) {
      this.dialog.close();
      this.dialog.classList.remove('is-closing');
      return;
    }
    this.dialog.classList.add('is-closing');
    this.closeTimer = setTimeout(() => {
      this.dialog.close();
      this.dialog.classList.remove('is-closing');
    }, 160);
  }

  clear(animate=false) {
    clearTimeout(this.timer);
    this.sequence += 1;
    this.abort?.abort();
    this.pending = false;
    this.dialog.setAttribute('aria-busy','false');
    this.deadline = null;
    this.sessionKey = null;
    this.close(!animate);
  }

  setExpiry(value) {
    clearTimeout(this.timer);
    this.stopProgress();
    const session = this.getSession();
    if (!session || !value) { this.clear(); return; }
    const key = `${session.session_id}:${session.generation_epoch}`;
    if (this.sessionKey !== key) {
      this.clear();
      this.sessionKey = key;
      this.lastRenewal = -Infinity;
    }
    this.deadline = Date.parse(value);
    if (!Number.isFinite(this.deadline)) { this.clear(); return; }
    this.timer=setTimeout(()=>this.tick(),0);
  }

  tick() {
    clearTimeout(this.timer);
    const session = this.getSession();
    if (!session || !this.deadline) { this.clear(); return; }
    if (this.protectedWork()) {
      this.close();
      this.timer = setTimeout(() => this.tick(),1000);
      return;
    }
    const remaining = this.deadline-Date.now();
    if (remaining<=0) {
      const id=session.session_id;
      this.clear(true);
      this.expire(id);
      return;
    }
    const windowSeconds = Math.min(session.idle_warning_seconds ?? 30,session.idle_timeout_seconds);
    if (remaining<=windowSeconds*1000) {
      clearTimeout(this.closeTimer);
      this.dialog.classList.remove('is-closing');
      if (!this.dialog.open) {
        this.error.textContent='';
        this.announcement.textContent='¿Sigues ahí? La sesión se cerrará por inactividad. Muévete o pulsa una tecla para continuar.';
        this.dialog.showModal();
      }
      this.countdown.textContent=`${Math.ceil(remaining/1000)} segundos`;
      this.progress.max=windowSeconds;
      this.progress.value=Math.min(windowSeconds,remaining/1000);
      this.animateProgress(remaining,windowSeconds);
    } else this.close();
    this.timer=setTimeout(()=>this.tick(),Math.min(1000,remaining));
  }

  async renew(force=false) {
    const session=this.getSession();
    if (!session || this.pending || !this.deadline || document.visibilityState==='hidden') return;
    if (Date.now()>=this.deadline && !this.protectedWork()) { this.tick(); return; }
    const minimum=this.dialog.open ? 1000 : Math.min(5000,session.idle_timeout_seconds*250);
    if (!force && Date.now()-this.lastRenewal<minimum) return;
    this.lastRenewal=Date.now();
    this.pending=true;
    this.dialog.setAttribute('aria-busy','true');
    const sequence=++this.sequence;
    const snapshot={schema_version:session.schema_version,kiosk_id:session.kiosk_id,
      session_id:session.session_id,generation_epoch:session.generation_epoch};
    const abort=new AbortController();
    this.abort=abort;
    try {
      const expiry=await this.requestRenewal(snapshot,AbortSignal.any([abort.signal,AbortSignal.timeout(8000)]));
      const current=this.getSession();
      if (sequence!==this.sequence || current?.session_id!==snapshot.session_id || current.generation_epoch!==snapshot.generation_epoch) return;
      if (!Number.isFinite(Date.parse(expiry)) || Date.parse(expiry)<=Date.now()) throw new Error('Missing server deadline');
      if (Date.parse(expiry)>Date.parse(current.expires_at)) current.expires_at=expiry;
      this.error.textContent='';
      this.setExpiry(current.expires_at);
    } catch(error) {
      if (sequence!==this.sequence) return;
      if (['session_expired','session_not_found','stale_generation'].includes(error.code)) {
        this.clear();
        this.expire(snapshot.session_id);
      } else if (this.dialog.open) {
        this.error.textContent='No se pudo ampliar la sesión. Inténtalo de nuevo antes de que termine.';
      }
    } finally {
      if (sequence===this.sequence) {
        this.pending=false;
        this.dialog.setAttribute('aria-busy','false');
      }
    }
  }
}
