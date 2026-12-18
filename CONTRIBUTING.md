# Contributing

## Commit messages and pull request titles

This repository follows [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<optional scope>): <description in lower case>
```

for example `fix(sort): allow descending values in the sort enum` or
`ci: test Python 3.11 to 3.15`. Common types are `feat`, `fix`, `docs`,
`test`, `ci`, `refactor` and `chore`.

Pull requests are squash-merged, and the commit on `main` takes the pull
request's title, so the title is what counts. The **PR title** workflow
checks it on every pull request.
