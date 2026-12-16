import importlib.util
import ipaddress
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("setup-institution.py")
spec = importlib.util.spec_from_file_location("setup_institution", SCRIPT)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


class InstitutionSetupTests(unittest.TestCase):
    def test_bootstrap_inventory_checks_exact_images_compose_ownership_and_health(self):
        plan = setup.build_plan("nextlife.localhost", "Synthetic Preview")
        setup.isolate(plan, 18089, 18449, "127.0.0.1")
        project = plan["isolation"]["project"]
        image_id = "sha256:" + "a" * 64
        services = {"nextlife": "NextLife", "nextdesign": "NextDesign"}

        def observe(overrides=None):
            def capture(args, *, capture_output, timeout):
                self.assertTrue(capture_output)
                self.assertEqual(timeout, 3)
                if args[:3] == ["docker", "image", "inspect"]:
                    self.assertIn(args[-1], plan["images"].values())
                    return subprocess.CompletedProcess(args, 0, image_id + "\n")
                self.assertEqual(args[:3], ["docker", "container", "inspect"])
                self.assertNotIn(".Config.Env", args[4])
                service = args[-1].removeprefix(project + "-").removesuffix("-1")
                fields = [plan["images"][services[service]], image_id, project, service, True, "healthy"]
                if service == "nextdesign" and overrides:
                    index, value = overrides
                    fields[index] = value
                return subprocess.CompletedProcess(args, 0, "\n".join(map(json.dumps, fields)))
            with patch.object(setup, "run", side_effect=capture):
                return setup.installed_module_record(plan)

        record = observe()
        self.assertEqual(record["scope"], "portal-bootstrap-observation")
        self.assertEqual(record["project"], project)
        self.assertEqual(record["unverifiedModules"], [])
        self.assertEqual([x["id"] for x in record["modules"]], list(services))
        for override in ((0, "not-the-pin"), (1, "sha256:" + "b" * 64), (2, "other"),
                         (3, "other"), (4, False), (4, 1), (5, None), (5, "starting")):
            with self.subTest(override=override):
                record = observe(override)
                self.assertEqual(record["unverifiedModules"], ["nextdesign"])
                self.assertEqual([x["id"] for x in record["modules"]], ["nextlife"])

    def test_bootstrap_inventory_cannot_confirm_missing_or_mutable_pins(self):
        plan = setup.build_plan("nextlife.localhost", "Synthetic Preview")
        plan["images"]["NextDesign"] = "nextdesign:latest"
        with patch.object(setup, "run", side_effect=subprocess.TimeoutExpired("docker", 3)) as docker:
            record = setup.installed_module_record(plan)
        self.assertEqual(record["modules"], [])
        self.assertEqual(record["unverifiedModules"], ["nextlife", "nextdesign"])
        self.assertEqual(docker.call_count, 1)

    def test_development_plan_is_http_and_isolated_without_host_changes(self):
        cmd = [sys.executable, str(SCRIPT), "--domain", "nextlife.localhost",
               "--institution", "NextLife Dev", "--plan"]
        result = json.loads(subprocess.check_output(cmd, text=True))
        self.assertEqual(result["browserUrl"], "http://nextlife.localhost:18089/")
        self.assertEqual(result["isolation"]["bind"], "127.0.0.1")
        self.assertNotEqual(result["isolation"]["project"], "nextlife-java-split")
        self.assertFalse(result["localHostsOptIn"])
        for disallowed in (["--server"], ["--configure-local-hosts"], ["--http-port", "8000"]):
            self.assertNotEqual(subprocess.run(cmd + disallowed, capture_output=True).returncode, 0)

    def test_development_resolution_rejects_non_loopback(self):
        profile = setup.build_plan("nextlife.localhost", "NextLife Dev")
        setup.isolate(profile, 18089, 18449, "127.0.0.1")
        with patch.object(setup, "resolved_addresses", return_value=set()):
            self.assertEqual(str(setup.verify_resolution(profile)), "127.0.0.1")
        with patch.object(setup, "resolved_addresses", return_value={ipaddress.ip_address("192.0.2.1")}):
            with self.assertRaises(ValueError):
                setup.verify_resolution(profile)

    def test_harran_selects_branded_digest(self):
        p = setup.build_plan("NextLife.Harran.edu.tr.", "Harran Üniversitesi")
        self.assertEqual((p["profile"], p["institutionDomain"]), ("harran", "harran.edu.tr"))
        self.assertEqual(p["portalDomain"], "nextlife.harran.edu.tr")
        self.assertEqual(p["identityDomain"], "nextid.harran.edu.tr")
        self.assertNotEqual(p["images"]["NextDesign"], setup.REGISTRY + setup.FRONTENDS["default"])
        self.assertEqual(p["modules"]["NextID"], "requires-verified-institution-profile")

    def test_harran_complete_plan_lists_blocked_modules_without_running_docker(self):
        command = [sys.executable, str(SCRIPT), "--domain", "nextlife.harran.edu.tr",
                   "--institution", "Harran Üniversitesi", "--require-complete",
                   "--module", "NextStorage", "--plan"]
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        p = json.loads(result.stdout)
        self.assertEqual(p["portalDomain"], "nextlife.harran.edu.tr")
        self.assertEqual(p["identityDomain"], "nextid.harran.edu.tr")
        self.assertEqual(p["execution"]["scope"], "complete-profile")
        self.assertFalse(p["execution"]["eligibleForPreflight"])
        self.assertIn("NextID", p["execution"]["blockedModules"])
        self.assertIn("NextStorage", p["execution"]["blockedModules"])
        self.assertEqual(len(p["execution"]["requiredModules"]), 20)
        self.assertEqual(len(p["execution"]["blockedModules"]), 18)
        self.assertEqual(p["execution"]["moduleBlockers"]["NextShield"], "JAVA_RUNTIME_UNVERIFIED")
        self.assertEqual(p["execution"]["moduleBlockers"]["NextAgora"], "REGISTRY_IMAGE_UNVERIFIED")
        self.assertNotIn("NextDesign", p["execution"]["blockedModules"])

    def test_harran_complete_execution_stops_before_reading_ports_or_calling_docker(self):
        from argparse import Namespace
        args = Namespace(domain="nextlife.harran.edu.tr", institution="Harran Üniversitesi",
                         server=True, isolated=False, bind=None, http_port=None, https_port=None,
                         module=[], cert=None, plan=False, require_complete=True)
        with patch.object(setup, "run") as run, patch.object(setup, "verify_resolution") as dns:
            with self.assertRaisesRegex(ValueError, "missing verified module installers: NextID"):
                setup.execute(args)
        run.assert_not_called()
        dns.assert_not_called()

    def test_core_plan_still_lists_only_pinned_services_as_required(self):
        command = [sys.executable, str(SCRIPT), "--domain", "harran.edu.tr",
                   "--institution", "Harran Üniversitesi", "--plan"]
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        execution = json.loads(result.stdout)["execution"]
        self.assertEqual(execution["requiredModules"], ["NextLife", "NextDesign"])
        self.assertEqual(execution["blockedModules"], [])
        self.assertTrue(execution["eligibleForPreflight"])

    def test_unlisted_institution_has_distinct_domains_and_no_fake_enablement(self):
        p = setup.build_plan("new-college.example", "New College")
        self.assertEqual(p["profile"], "default")
        self.assertEqual(p["institutionName"], "New College")
        self.assertEqual(p["language"]["default"], "en")
        self.assertEqual(len(p["language"]["standardLanguages"]), 10)
        self.assertEqual([x for x, state in p["modules"].items() if state == "bootstrap-enabled"],
                         ["NextLife", "NextDesign"])
        self.assertFalse(p["data"]["externalAiEnabled"])

    def test_rejects_paths_urls_ports_and_newline_injection(self):
        for bad in ("https://x.example", "x.example:443", "x.example/a", "x.example\nA=1",
                    "127.0.0.1", "*.example.edu", "x..edu"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                setup.build_plan(bad, "Example")
        with self.assertRaises(ValueError):
            setup.build_plan("x.example", "Example\nInstitution")

    def test_install_env_pins_both_images_and_local_is_loopback(self):
        p = setup.build_plan("x.example", "Example")
        env = setup.configure(p, ("/tmp/test cert.pem", "/tmp/test key.pem"))
        for key in ("NEXTLIFE_BACKEND_IMAGE", "NEXTDESIGN_FRONTEND_IMAGE"):
            self.assertRegex(env, rf"{key}=ghcr\.io/[^\n]+@sha256:[a-f0-9]{{64}}\n")
        self.assertIn("NEXTLIFE_TLS_BIND=127.0.0.1\n", env)
        p["deployment"] = "server"
        self.assertIn("NEXTLIFE_TLS_BIND=0.0.0.0\n", setup.configure(p, ("/x", "/y")))

    def test_refuses_tls_without_both_inputs(self):
        with self.assertRaises(ValueError):
            setup.certificate_paths(None, None, "nextlife.x.example", True)
        with self.assertRaises(ValueError):
            setup.certificate_paths("/x.pem", None, "nextlife.x.example", False)

    def test_wrong_existing_stack_is_not_changed(self):
        with patch.object(setup, "run", side_effect=[
            subprocess.CompletedProcess([], 0, "container-id\n"),
            subprocess.CompletedProcess([], 0, "NEXTLIFE_DOMAIN=nextlife.old.example\n"),
        ]) as runner:
            with self.assertRaisesRegex(ValueError, "different NextLife domain"):
                setup.ensure_same_stack("nextlife.new.example")
            self.assertEqual(runner.call_count, 2)

    def test_existing_unmanaged_same_domain_is_not_replaced(self):
        with patch.object(setup, "run", side_effect=[
            subprocess.CompletedProcess([], 0, "container-id\n"),
            subprocess.CompletedProcess([], 0, "NEXTLIFE_DOMAIN=nextlife.x.example\n"),
        ]):
            with self.assertRaisesRegex(ValueError, "not managed"):
                setup.ensure_same_stack("nextlife.x.example")

    def test_institution_isolations_use_distinct_projects_and_port_bindings(self):
        h = setup.build_plan("harran.edu.tr", "Harran")
        p = setup.build_plan("campus.example", "Campus")
        setup.isolate(h, 19080, 19443, "127.0.0.1")
        setup.isolate(p, 19081, 19444, "127.0.0.2")
        self.assertNotEqual(h["isolation"]["project"], p["isolation"]["project"])
        alias = setup.build_plan("nextlife.campus.example", "Changed display name")
        setup.isolate(alias, 19081, 19444, "127.0.0.2")
        self.assertEqual(alias["isolation"]["project"], p["isolation"]["project"])
        env = setup.configure(p, ("/tmp/cert", "/tmp/key"))
        self.assertIn("NEXTLIFE_HTTP_PORT=19081\n", env)
        self.assertIn("NEXTLIFE_TLS_PORT=19444\n", env)
        self.assertIn("NEXTLIFE_HTTP_BIND=127.0.0.2\n", env)
        self.assertIn("NEXTLIFE_TLS_BIND=127.0.0.2\n", env)

    def test_isolation_is_local_and_rejects_colliding_or_privileged_ports(self):
        p = setup.build_plan("campus.example", "Campus")
        for values in ((19080, 19080, "127.0.0.1"), (12, 19443, "127.0.0.1"),
                       (19080, 19443, "0.0.0.0")):
            with self.assertRaises(ValueError):
                setup.isolate(p, *values)
        with self.assertRaises(ValueError):
            setup.isolate(setup.build_plan("campus.example", "Campus", True),
                          19080, 19443, "127.0.0.1")

    def test_missing_and_unexpected_resolution_fail(self):
        p = setup.build_plan("x.example", "Example")
        with patch.object(setup, "resolved_addresses", return_value=set()):
            with self.assertRaisesRegex(ValueError, "Local hostname not ready"):
                setup.verify_resolution(p)
        with patch.object(setup, "resolved_addresses", return_value={ipaddress.ip_address("203.0.113.4")}):
            with self.assertRaisesRegex(ValueError, "Refusing to override"):
                setup.local_hosts_mapping(p)
            with self.assertRaisesRegex(ValueError, "Local hostname not ready"):
                setup.verify_resolution(p)
        p["deployment"] = "server"
        with self.assertRaisesRegex(ValueError, "server-address"):
            setup.verify_resolution(p)

    def test_browser_uses_ordinary_resolution_and_checks_identity(self):
        p = setup.build_plan("x.example", "Example")
        values = ["<html></html>", '{"service":"nextlife","status":"ok"}',
                  '{"auth":{"url":"https://nextid.x.example"}}', '{"provider":"nextdesign"}']
        with patch.object(setup, "run", side_effect=[subprocess.CompletedProcess([],0,x) for x in values]) as run:
            setup.verify_browser_address("http://nextlife.x.example:18088/", p, attempts=1)
            for args, kwargs in run.call_args_list:
                self.assertNotIn("--resolve", args[0])
                self.assertNotIn("-k", args[0])
        values[2] = '{"auth":{"url":"https://nextid.other.example"}}'
        with patch.object(setup, "run", side_effect=[subprocess.CompletedProcess([],0,x) for x in values]):
            with self.assertRaisesRegex(ValueError, "not verified"):
                setup.verify_browser_address("http://nextlife.x.example:18088/", p, attempts=1)

    def test_plan_without_docker(self):
        out = subprocess.check_output([sys.executable, str(SCRIPT), "--plan", "--domain", "x.example",
                                       "--institution", "Example"], text=True)
        self.assertEqual(json.loads(out)["portalDomain"], "nextlife.x.example")
