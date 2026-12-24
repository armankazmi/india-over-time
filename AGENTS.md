# Working on India Over Time

Read the [README](README.md), [architecture guide](docs/ARCHITECTURE.md), and
[contribution guide](CONTRIBUTING.md).

Keep computations in Python and render prepared values in the frontend.
Preserve the distinction between fixed-period comparisons and registered
findings. Check that changes preserve source vintages, gaps and comparability
boundaries.

Use synthetic test inputs. Keep publisher files, credentials and tool state
outside Git. The only generated results in Git are the prepared inputs under
`frontend/src/` listed in the architecture guide. Run the [repository checks](README.md#checks)
before submitting changes.
