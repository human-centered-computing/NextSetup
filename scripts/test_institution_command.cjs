"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const build = require("../docs/institution-command.js");
test("Harran plan validates Docker and quotes the institution locally", () => {
  const command = build("harran.edu.tr", "Harran Üniversitesi", "plan");
  assert.match(command, /docker info/);
  assert.match(command, /git pull --ff-only origin main/);
  assert.match(command, /--domain 'harran\.edu\.tr' --institution 'Harran Üniversitesi' --plan/);
});
test("install mode passes only the verified installer inputs", () => {
  const command = build("example.edu", "O'Neil Institute", "install");
  assert.match(command, /--institution 'O'"'"'Neil Institute'/);
  assert.doesNotMatch(command, /--plan|--server|sudo|docker system prune/);
});
test("reject unsupported characters, line breaks, paths and program switches", () => {
  assert.throws(() => build("https://example.edu", "Example", "install"));
  assert.throws(() => build("example.edu", "Example\nOther", "install"));
  assert.throws(() => build("example.edu", "Example $(id)", "install"));
  assert.throws(() => build("example.edu", "Example", "--server"));
});

test("independent institution requires two distinct unprivileged ports", () => {
  const args = { httpPort: "19080", httpsPort: "19443" };
  assert.match(build("hacettepe.edu.tr", "Hacettepe Üniversitesi", "install", args),
    /--isolated --http-port 19080 --https-port 19443/);
  assert.throws(() => build("hacettepe.edu.tr", "Example", "install",
    { ...args, httpsPort: "443" }));
  assert.throws(() => build("hacettepe.edu.tr", "Example", "install",
    { ...args, httpsPort: "19080" }));
});

test("local address mapping is opt-in for installs and a plan remains read-only", () => {
  assert.doesNotMatch(build("example.edu", "Example", "install"), /--configure-local-hosts/);
  assert.match(build("example.edu", "Example", "install", null, true), /--configure-local-hosts/);
  assert.doesNotMatch(build("example.edu", "Example", "plan", null, true), /--configure-local-hosts/);
});

test("server instructions require approved DNS and certificate paths for install", () => {
  const server = { address: "203.0.113.17", cert: "/etc/tls/harran.crt", key: "/etc/tls/harran.key" };
  assert.match(build("harran.edu.tr", "Example", "install", null, false, server),
    /--server --server-address '203\.0\.113\.17' --cert '\/etc\/tls\/harran.crt'/);
  assert.throws(() => build("harran.edu.tr", "Example", "install", null, false, { ...server, key: "" }));
  assert.throws(() => build("harran.edu.tr", "Example", "install", null, false, { ...server, address: "203.0.113.256" }));
});

test("update points only to an explicitly chosen private state directory", () => {
  const command = build("harran.edu.tr", "Harran", "update", null, false, null,
    "/Users/test/NextLife Harran");
  assert.match(command, /--state '\/Users\/test\/NextLife Harran' --update/);
  assert.throws(() => build("harran.edu.tr", "Harran", "update", null, false, null, "relative"));
});
