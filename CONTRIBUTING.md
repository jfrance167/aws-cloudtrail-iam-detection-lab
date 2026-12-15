# Contributing to the CloudTrail and IAM detection lab

Keep each change focused on one detection, its evidence or the infrastructure that supports it. Describe the expected signal and include a benign case that should stay quiet.

## Validate offline

Use Python 3.13, the interpreter used in CI. Run from the repository root with the standard library. No cloud credentials or infrastructure changes are needed.

```sh
python -m unittest discover -s tests -v
python scripts/validate_fixtures.py
```

Expect `OK` and five synthetic passes, AWS-CT-001 through AWS-CT-005. Compare each result with the [detection catalog](detections/catalog.md). These checks exercise the local model. Leave live delivery unchecked in the [validation record](VALIDATION.md) until an authorized sandbox run supplies evidence.

## Before submitting

- Add invented events under `evidence/synthetic/` and the matching expectation or boundary test. Keep account identifiers, resource names and times fictional.
- Keep Terraform state, credentials, real logs and account metadata out of commits. Follow the [security policy](SECURITY.md) and [sanitization guide](docs/sanitization-guide.md).
- Include the affected detection ID, Python version, commands and results in your pull request. Explain any differences between local evaluation and the service configuration. Describe Terraform validation separately for infrastructure changes.
