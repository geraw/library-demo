"use strict";

const {test} = require("node:test");
const assert = require("node:assert/strict");
const {assessTrace} = require("./business_states");

function event(method, path, parameters, status) {
    return {data: {lib: "REST", method, url: "http://localhost" + path,
        parameters, expectedResponseCodes: [status]}};
}
const loan = (u,b,status=201) => event("POST","/loans",{userId:u,bookId:b},status);
const hold = (h,u,b,status=201) => event("POST","/holds",{id:h,userId:u,bookId:b},status);
const ret = (u,b,status=200) => event("DELETE",`/loans/@{USER${u}}/@{BOOK${b}}`,{},status);
const cancel = (h,status=200) => event("DELETE",`/holds/@{HOLD${h}}`,{},status);
const loanRead = (u,b,present) => event("GET","/loans",{
    userId:`@{USER${u}}`,bookId:`@{BOOK${b}}`,
    description:`Verify: Loan ${u}/${b} is ${present ? "listed in" : "absent from"} loans`},200);
const holdRead = (h,present=true) => event("GET","/holds",{q:`@{HOLD${h}}`,
    description:`Verify: Hold ${h} is ${present ? "listed in" : "absent from"} holds`},200);
const deleteBook = b => event("DELETE",`/books/@{BOOK${b}}`,{},200);

test("cross-path requires typed edges over four distinct vertices", () => {
    assert.equal(assessTrace([loan(1,1),loan(2,2),hold(1,1,2)])[16],2);
    assert.equal(assessTrace([hold(1,1,1),loan(1,2),hold(2,2,2)])[16],2);
    assert.equal(assessTrace([loan(1,1),hold(1,1,2),hold(2,1,3)])[16],null);
    assert.equal(assessTrace([loan(1,1),loan(2,2),hold(1,1,2,400)])[16],null);
});

test("return window credits the exact absence read only before borrow or deletion", () => {
    assert.equal(assessTrace([loan(1,1),ret(1,1),loanRead(1,1,false)])[18],2);
    for (const trace of [
        [loan(1,1),ret(1,1,404),loanRead(1,1,false)],
        [loan(1,1),ret(1,1),loanRead(2,1,false)],
        [loan(1,1),ret(1,1),loan(2,1),loanRead(1,1,false)],
        [loan(1,1),ret(1,1),deleteBook(1),loanRead(1,1,false)],
    ]) assert.equal(assessTrace(trace)[18],null);
});

test("independent hold cancellation requires a verified surviving sibling", () => {
    assert.equal(assessTrace([hold(1,1,1),hold(2,2,1),cancel(1),holdRead(2)])[19],3);
    for (const trace of [
        [hold(1,1,1),hold(2,1,1),cancel(1),holdRead(2)],
        [hold(1,1,1),hold(2,2,2),cancel(1),holdRead(2)],
        [hold(1,1,1),hold(2,2,1),cancel(1,404),holdRead(2)],
        [hold(1,1,1),hold(2,2,1),cancel(1),holdRead(1,false)],
        [hold(1,1,1),hold(2,2,1),cancel(1),cancel(2),holdRead(2)],
    ]) assert.equal(assessTrace(trace)[19],null);
});

test("reuse requires a successful release, new same-book loan and exact verification", () => {
    assert.equal(assessTrace([loan(1,1),ret(1,1),loan(2,1),loanRead(2,1,true)])[20],3);
    assert.equal(assessTrace([loan(1,1),ret(1,1),loan(1,1),loanRead(1,1,true)])[20],3);
    for (const trace of [
        [loan(2,1),loanRead(2,1,true)],
        [loan(1,1),ret(1,1),loan(2,1,400),loanRead(2,1,true)],
        [loan(1,1),ret(1,1),loan(2,2),loanRead(2,2,true)],
        [loan(1,1),ret(1,1),loan(2,1)],
        [loan(1,1),ret(1,1),deleteBook(1),loan(2,1),loanRead(2,1,true)],
    ]) assert.equal(assessTrace(trace)[20],null);
});

