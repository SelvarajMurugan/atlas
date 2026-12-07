"""Safe local change exercise. Apply/revert only the synthetic fixture, not real repositories."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('action',choices=['apply','revert']);a=p.parse_args()
root=Path(__file__).resolve().parents[1]/'sample-repositories/demo-identity-service/src'
service=root/'IdentityService.java';policy=root/'PolicyService.java';s=service.read_text()
field='  private final LoginResponseFactory response;';field_new=field+'\n  private final PolicyService policyService;'
call='    Token token = tokenClient.issue(account);';call_new='    policyService.validate(account);\n'+call
fixture='class PolicyService {\n  public void validate(Account account) {\n    // Synthetic demonstration only.\n  }\n}\n'
if a.action=='apply':
    if policy.exists() or field_new in s or call_new in s or s.count(field)!=1 or s.count(call)!=1:raise SystemExit('Unexpected fixture state; no changes made.')
    policy.write_text(fixture);service.write_text(s.replace(field,field_new).replace(call,call_new));print('Added PolicyService.validate() call and source file. Click Rescan source.')
else:
    if not policy.exists() or policy.read_text()!=fixture or field_new not in s or call_new not in s:raise SystemExit('Expected demo change not found; no changes made.')
    service.write_text(s.replace(field_new,field).replace(call_new,call));policy.unlink();print('Restored fixture. Click Rescan source.')
