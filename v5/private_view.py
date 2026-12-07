"""Loopback-only reader for independent GitHub App watcher databases."""
import argparse
from contextlib import closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sqlite3
import ssl
import time
from urllib.parse import parse_qs, urlsplit

from .flows import describe
from .workspace import page,action
from .identity import principal
from .account import github_scope
from .engine import project, dump
from .providers import ROOT


def unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError('Duplicate policy key')
    return result


def grants(policy, fingerprint, authorization=None, profile=None):
    # Re-read on each request. No fallback to expired or cached grants.
    config = json.loads(policy.read_text(encoding='utf-8-sig'), object_pairs_hook=unique)
    entitlements={} if 'sso' in config else None
    viewer = config['viewers'][principal(config,fingerprint,authorization,entitlements=entitlements)]
    expiry = viewer['expires']
    if type(expiry) is not int or expiry <= time.time():
        raise PermissionError
    result = {}
    for org, ids in viewer['repositories'].items():
        if not re.fullmatch('[a-z0-9][a-z0-9-]{0,38}', org):
            raise ValueError
        if not isinstance(ids, list) or any(type(i) is not int or i < 1 for i in ids):
            raise ValueError
        source = config['sources'][org]
        if not source['scope'].startswith('github:' + org + ':'):
            raise ValueError
        if entitlements is not None:
            ids=set(ids)&entitlements.get(org,set())
        if ids:
            result[org] = (source, {f'github:{org}:{i}' for i in ids})
    identity='Corporate SSO' if entitlements is not None else 'Certificate user'
    if 'githubUser' in viewer:
        login,result=github_scope(viewer['githubUser'],result)
        identity='@'+login
    if profile is not None:
        profile.update(identity=identity,organizations=sorted(result))
    if not result:
        raise PermissionError
    return result


def visible_urls(source,view):
    from urllib.parse import urlsplit
    urls={}
    for repo in view['repositories']:
        value=source.get('serviceUrls',{}).get(repo['id'])
        if not value:continue
        parsed=urlsplit(value)
        if parsed.scheme=='https' and parsed.hostname and not (parsed.username or parsed.password or parsed.query or parsed.fragment):
            urls[repo['id']]=value.rstrip('/')
    return urls


def read_view(source, allowed):
    file = Path(source['state'])
    if not file.is_absolute():
        raise ValueError
    with closing(sqlite3.connect(file.as_uri() + '?mode=ro', uri=True, timeout=2)) as db:
        db.execute('BEGIN')
        values = {k:json.loads(v) for k,v in db.execute(
            "SELECT key,value FROM state WHERE key IN ('scope','mode','health','snapshot')")}
        if values['scope'] != source['scope'] or values['mode'] != 'RESTRICTED_PILOT_METADATA':
            raise PermissionError
        health = values['health']
        if health['ok'] is not True or not 0 <= time.time() - health['at'] < 900:
            raise PermissionError
        if db.execute('SELECT 1 FROM events WHERE processed=0 LIMIT 1').fetchone():
            raise PermissionError
        snapshot = values['snapshot']
        if snapshot['mode'] != values['mode']:
            raise PermissionError
        view = project(snapshot, allowed)
        if not view['repositories']:
            raise PermissionError
        return view


class Reader(BaseHTTPRequestHandler):
    def handle(self):
        try:
            super().handle()
        except (ssl.SSLError, ConnectionError, TimeoutError):
            # A failed client handshake must never reach a route or disclose details.
            self.close_connection = True

    def log_message(self, *args):
        pass

    def do_POST(self):
        if urlsplit(self.path).path!='/api/workspace' or self.headers.get_content_type()!='application/json' or self.headers.get('X-Atlas-Request')!='workspace':
            return self.reply(403,b'{}')
        self.do_GET()

    def do_GET(self):
        if self.headers.get('Host') not in {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}:
            return self.reply(403, b'{}')
        try:
            fingerprint = hashlib.sha256(self.connection.getpeercert(binary_form=True)).hexdigest()
            profile={}
            def current():
                return grants(self.server.policy,fingerprint,self.headers.get('Authorization'),profile)
            scopes = current()
            if self.command=='GET' and urlsplit(self.path).path=='/workspace':
                return self.reply(200,page(True).encode(),'text/html')
            url = urlsplit(self.path)
            args = parse_qs(url.query, strict_parsing=True, max_num_fields=1)
            org = args.get('org', [sorted(scopes)[0]])[0]
            source, allowed = scopes[org]
            if url.path=='/api/workspace' and self.command=='POST':
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=4096:raise ValueError
                body=json.loads(self.rfile.read(length),object_pairs_hook=unique)
                view=read_view(source,allowed)
                result=action(view,body,source)
                if current()!=scopes or read_view(source,allowed)['version']!=view['version']:raise PermissionError
                return self.reply(200,dump(result).encode())
            if url.path == '/':
                return self.reply(200, self.server.html, 'text/html')
            if url.path == '/organizations':
                return self.reply(200, dump(sorted(scopes)).encode())
            if url.path == '/snapshot':
                result = describe(read_view(source, allowed))
                if current() != scopes:
                    raise PermissionError
                return self.reply(200, dump(dict(result, organization=org,account=profile,serviceUrls=visible_urls(source,result))).encode())
        except (ValueError, KeyError, TypeError, AttributeError, OSError, sqlite3.Error, RuntimeError):
            pass
        if self.command=='GET' and self.path.partition('?')[0] in ('/','/workspace'):
            return self.reply(403,b'<html lang="en"><title>Atlas access</title><h1>Access unavailable</h1><p>Sign in through your approved corporate gateway. Ask your organization administrator to check repository read access, GitHub App installation and Atlas grants. No private inventory is shown.</p></html>','text/html')
        self.reply(403, b'{}')

    def reply(self, status, body, kind='application/json'):
        self.send_response(status)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Server(ThreadingHTTPServer):
    # Bound TLS handshakes and outstanding work. Reject overload without queuing secrets.
    def process_request(self, request, address):
        if not self.capacity.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,address)
        except Exception:
            self.capacity.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request,address)
        finally:
            self.capacity.release()

    def get_request(self):
        conn, addr = super().get_request()
        conn.settimeout(8)
        return self.context.wrap_socket(conn, server_side=True, do_handshake_on_connect=False), addr


def build(policy, cert, key, ca, port):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(cert, key)
    context.load_verify_locations(cafile=str(ca))
    context.verify_mode = ssl.CERT_REQUIRED
    html = (ROOT/'v5/viewer.html').read_text(encoding='utf-8')
    theme = (ROOT/'v5/atlas-theme.css').read_text(encoding='utf-8')
    html = html.replace('</head>', f'<style>{theme}</style></head>').replace('<body>', '<body data-restricted="true">')
    html = html.replace('<h1>Repository Intelligence</h1>', '<h1>Repository Intelligence</h1><a id="private-workspace" href="/workspace">Intelligence workspace</a>')
    html = html.replace('Local sample workspace', 'Engineering Atlas · Restricted GitHub').replace('Local workspace › Sample repositories', 'Checking access…')
    html = re.sub(r'<nav aria-label="Repository sources">.*?</nav>', '<nav id="org-links" aria-label="Organizations"></nav>', html, flags=re.S)
    html = re.sub(r'<div class="notice">Automatically.*?</div>', '<div class="notice">Authorized repositories only · Source candidates · No runtime calls or AI</div>', html, count=1)
    server = Server(('127.0.0.1', port), Reader)
    import threading
    server.capacity=threading.BoundedSemaphore(32)
    server.policy, server.context, server.html = Path(policy), context, html.encode()
    return server


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('policy','cert','key','ca'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--port', type=int, default=8767)
    with build(**vars(parser.parse_args())) as server:
        server.serve_forever()
