# Limitations, trademarks and disclaimer

[Back to the README](../README.md)

## Limitations

- The data is synthetic and simplified. Cost models, capacity rules and policies are
  illustrative, not engineering or finance guidance.
- The photos are drawn illustrations, labeled as such. They show how an image check works, not
  how well a model reads real photographs.
- This is a demonstration, not a production system: no authentication, no multi-user state,
  no real ERP write-back.
- AgentCore Runtime, IoT SiteWise, Step Functions and Amazon Quick are part of the target design,
  not of the running code.

## Third-party software

The repository does not include or modify any third-party code. `pip install -r requirements.txt`
downloads these packages under their own licenses (as reported by the versions the demo was
built with). Check them before you redistribute anything.

| Package | License |
|---|---|
| strands-agents, boto3, pyarrow, streamlit | Apache-2.0 |
| pandas, numpy, python-dotenv | BSD-3-Clause |
| duckdb, pytest, python-pptx | MIT |
| Pillow | MIT-CMU |
| fpdf2 | LGPL-3.0 (installed unmodified as a dependency, not bundled) |

## Trademarks

Claude is a trademark of Anthropic. Amazon Web Services, Amazon Bedrock and related names are
trademarks of Amazon.com, Inc. or its affiliates. All other names in this repository
(Cloud Nine Fizz Works, Lucky Basket Mart, Twistwell Machines and the rest) are fictional.
The author searched for conflicts with these fictional names before publishing and found none.
That is not legal advice or a trademark clearance. If a name matches a mark you own, please
open an issue.

## Disclaimer

Fictional company, people and data. This is a pattern built on Amazon Bedrock. It is not
Anthropic's Claude for Manufacturing plugin, and it is not affiliated with or endorsed by
Anthropic. Sample photographs were drawn for this demo. Any resemblance to real companies or
people is coincidental. The material is a demonstration, provided as is without warranty. It is
not engineering, financial or purchasing advice.
