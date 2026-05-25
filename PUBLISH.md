# Publishing `sentry-uav` to PyPI

This document describes how to publish a release to PyPI. The same flow works
for the initial `0.0.0` name reservation and for any future release.

## Prerequisites (one time setup)

### 1. Create the PyPI account

1. Sign up at https://pypi.org/account/register/
2. Verify the email address.
3. Enable two factor authentication (PyPI now requires it for upload).

### 2. Create an API token

1. After signing in, go to https://pypi.org/manage/account/token/
2. Click **Add API token**.
3. For the **first ever upload of `sentry-uav`**, select scope **Entire account**.
   PyPI does not let project scoped tokens be created until the project exists.
4. Copy the token (`pypi-<long-string>`). Treat it like a password.

After the very first upload, create a second token scoped to the project
`sentry-uav` and delete the account wide one. Use the project scoped token
for every release going forward.

### 3. Configure credentials locally

Create `~/.pypirc` with the following content. Replace `<TOKEN>` with the
real value, keep the literal username `__token__`:

```ini
[distutils]
index-servers =
    pypi
    testpypi

[pypi]
username = __token__
password = <TOKEN>

[testpypi]
repository = https://test.pypi.org/legacy/
username = __token__
password = <TEST_PYPI_TOKEN>
```

On Windows the file path is `%USERPROFILE%\.pypirc`. Restrict permissions so
other accounts cannot read the token.

### 4. Install build tooling

```powershell
python -m pip install --user --upgrade build twine
```

`build` is the PEP 517 frontend, `twine` validates and uploads artifacts.

## Release flow

Run every command from inside `C:\python-projects\drones\sentry-uav\`.

### 1. Clean previous artifacts

```powershell
Remove-Item -Recurse -Force dist, build, src\sentry_uav.egg-info -ErrorAction SilentlyContinue
```

### 2. Build the sdist and the wheel

```powershell
python -m build
```

Expected output: two files in `dist/`, named like
`sentry_uav-<VERSION>.tar.gz` and `sentry_uav-<VERSION>-py3-none-any.whl`.

For the placeholder release, this already happened on 2026-05-25 and produced
`sentry_uav-0.0.0.tar.gz` and `sentry_uav-0.0.0-py3-none-any.whl`.

### 3. Validate the metadata

```powershell
python -m twine check dist\*
```

Both files must report `PASSED`. Common issues:

- `description has invalid markup`: validate the README renders cleanly.
- `Unknown distribution option`: pyproject.toml has a typo or unknown key.

### 4. Optional, dry run against TestPyPI

```powershell
python -m twine upload --repository testpypi dist\*
```

Install from TestPyPI to confirm:

```powershell
python -m pip install --index-url https://test.pypi.org/simple/ --no-deps sentry-uav==0.0.0
```

### 5. Upload to real PyPI

```powershell
python -m twine upload dist\*
```

Twine prints the URL of the new release. For the placeholder it will be
https://pypi.org/project/sentry-uav/0.0.0/

### 6. Verify the upload

```powershell
python -m pip install sentry-uav==0.0.0
python -c "import sentry_uav; print(sentry_uav.__version__)"
```

Expected output: `0.0.0`.

## Troubleshooting

### `HTTPError: 403 Invalid or non-existent authentication information`

The API token is wrong, expired, or scoped to a different project. Regenerate
it on the PyPI account page.

### `HTTPError: 400 The name 'sentry-uav' is already taken`

Someone registered the name first. Pick a fallback such as `sentry-uav-pkg`
or `sentryuav` and update `name` in `pyproject.toml`, then start over from
step 1.

### `HTTPError: 400 File already exists`

A file with that exact name and version was uploaded before. PyPI does not
allow overwriting. Bump the version in `pyproject.toml`, rebuild, upload.

### Build fails with `error: invalid command 'bdist_wheel'`

`wheel` is missing from the build environment. Already pinned in the
`[build-system]` block of `pyproject.toml`; if the error appears anyway,
reinstall `build` with `python -m pip install --upgrade build`.

## Versioning policy

This project follows strict semver (semver.org):

- `0.0.x` is the name reservation series. Do not depend on it.
- `0.1.0` is the first functional release, tied to the SoftwareX submission.
- `0.x.y` allows breaking changes between minor versions, documented in
  `CHANGELOG.md`.
- `1.0.0` freezes the public API.
