## [unreleased]

### 🚀 Features

- Add common module to build process and verify inclusion in zip file
## [Rel-004-20261229030515] - 2026-12-29

### 🚀 Features

- Add SSM Parameter Store helpers and structured logging
- Update build workflow to use S3 versioning and modify README for new parameters
- Implement S3 versioning for layer uploads and handle version ID errors
- Add parameter overrides for layer upload in CI workflow

### 🐛 Bug Fixes

- Update requirements path in CI workflow to point to src directory
- Update CI workflow description and S3 key for layer zip
- Update S3_KEY to use event repository name in CI workflow
- Update CI workflow to use main branch for reusable workflow

### 📚 Documentation

- Update CHANGELOG.md [skip ci]
## [Rel-003-20261228191536] - 2026-12-28

### 🐛 Bug Fixes

- Update import paths for clients to use common.core namespace
- Update S3 key format for layer upload and add layer-run-id input for deployment
- Update S3 key format for layer artifacts in build and deploy workflows
- Simplify run-name in build workflow and update deploy workflow to use main branch
- Update README.md to clarify build and deploy workflows, including run ID usage

### 📚 Documentation

- Update CHANGELOG.md [skip ci]
## [Rel-002-20261228162437] - 2026-12-28

### 🚀 Features

- Add deploy and delete workflows for CloudFormation stack management

### 📚 Documentation

- Update CHANGELOG.md [skip ci]
## [Rel-001-20261228160317] - 2026-12-28

### 📚 Documentation

- Update CHANGELOG.md [skip ci]
