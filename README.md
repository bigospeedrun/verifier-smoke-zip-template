<!-- result start -->
> [!TIP]
> **Your proof is ready to send.** [Open the form](https://github.com/bigospeedrun/verifier/issues/new?template=lean-submission.yml&repository=https%3A%2F%2Fgithub.com%2Fbigospeedrun%2Fverifier-smoke-zip-template&commit=6b748275b30f74462f3528419845b08edc7dbb40&bound=n%5E9%2F4+log%5E2&title=%5BLean+submission%5D+matrix-multiplication+n%5E9%2F4+log%5E2). In the form, choose the problem `matrix-multiplication`, check the bound, and press **Create**.
>
> Lean files: 3. Other files that were left out: 1. Commit: `6b748275b30f74462f3528419845b08edc7dbb40`
<!-- result end -->

# Send a Lean proof to Big O Speedrun as one zip

You can do all steps in the browser of a phone. You need a GitHub account.

**What goes in the zip:** `Submission.lean`, and your other Lean files in a folder `Submission`. One zip is for one result.

## Steps

1. [Make your copy of this repository](https://github.com/new?template_name=submission-template&template_owner=bigospeedrun). Type any name, choose **Public** and press **Create repository**.
2. In your copy, [open the upload page](../../upload/main), choose your zip and press **Commit changes**.
3. Wait one minute, and open the first page of your copy again. The box at the top shows a link to the form, or says what is wrong with the zip.
4. Open the form with that link. Choose your problem, check the bound, and press **Create**.

For the next result, start at step 2 with the same copy. The link of an earlier result still works.

## Good to know

- The link fills in your repository and the commit. It also fills in the bound when the zip has a file `manifest.json`, such as `{"problem": "3sum", "bound": "1999/1000"}`.
- Limits: 25 MB for the zip (GitHub's limit for an upload in the browser), 20 MB for each Lean file, and 150 MB for all files together.
- A zip with a password, with links, or with paths outside its folder is not accepted.
- The files in the zip replace the files of your last upload. The Lean options and the Lake files come from the verifier, so other files are left out.
- The rules for each problem are in the [verifier's guide](https://github.com/bigospeedrun/verifier#submit).

The form, if you want to fill it in by hand: [Lean proof submission](https://github.com/bigospeedrun/verifier/issues/new?template=lean-submission.yml)
