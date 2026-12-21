//////////////////////////////////////////////////////////////////////////
// Data access layer for the Context model.
//
// This file owns the in-memory entities and queries used by ctx.bthread.
// It should not know REST paths, request bodies, status-code conventions, or
// how interface events are encoded. The interface layer classifies concrete
// events with EventSets such as AnyBookAdded and converts them to semantic
// event data with extractEventData(). The DAL only consumes those abstractions.
// This is the model's expected state, not a mirror read directly from the SUT.
// Entities represent business objects, relationship records represent meaningful
// combinations, effects apply expected transitions, and queries expose operation
// preconditions. The pattern is reusable; the entities and rules below are Library-specific.
//////////////////////////////////////////////////////////////////////////

// Context keys are type-qualified logical identities, not SUT-issued ids.
// Choose a key matching each domain entity's identity (here loans use a user/book
// pair, holds have their own id). Keep keys and foreign-key fields consistent.
function bookId(id) {
	return "book:" + id;
}

function userId(id) {
	return "user:" + id;
}

function loanId(userIdValue, bookIdValue) {
	return "loan:" + userIdValue + ":" + bookIdValue;
}

function holdId(id) {
	return "hold:" + id;
}

function userBookId(userIdValue, bookIdValue) {
	return "user-book:" + userIdValue + ":" + bookIdValue;
}

function sameId(left, right) {
	return String(left) === String(right);
}

function removeWhere(queryName, predicate) {
	let entities = ctx.runQuery(queryName);
	for (let e of entities) {
		if (!predicate || predicate(e)) {
			ctx.removeEntity(e.id);
		}
	}
}

function entityExists(queryName, id) {
	let entities = ctx.runQuery(queryName);
	for (let e of entities) {
		if (sameId(e.id, id)) {
			return true;
		}
	}
	return false;
}

// UserBook is a derived relationship: one candidate pair for each existing user
// and book. It is not a REST resource or evidence of an active loan/hold.
// It lets Context queries spawn stories for eligible pairs. Other domains may
// need different relationships rather than a Cartesian product of their entities.
function createUserBook(userIdValue, bookIdValue) {
	if (entityExists('UserBook.All', userBookId(userIdValue, bookIdValue))) return;
	ctx.insertEntity(ctx.Entity(userBookId(userIdValue, bookIdValue), 'user-book', {
		bookid: bookIdValue,
		userid: userIdValue
	}));
}

function hasLoanForBook(bookIdValue) {
	return ctx.runQuery('Loan.All').some(function (loan) {
		return sameId(loan.bookid, bookIdValue);
	});
}

function hasLoanForUser(userIdValue) {
	return ctx.runQuery('Loan.All').some(function (loan) {
		return sameId(loan.userid, userIdValue);
	});
}

function hasHoldForBook(bookIdValue) {
	return ctx.runQuery('Hold.All').some(function (hold) {
		return sameId(hold.bookid, bookIdValue);
	});
}

function hasHoldForUser(userIdValue) {
	return ctx.runQuery('Hold.All').some(function (hold) {
		return sameId(hold.userid, userIdValue);
	});
}

function createBookEntity(data) {
	if (entityExists('Book.All', bookId(data.id))) return;
	// bp.log.info("DAL create book {0}", data.id);
	ctx.insertEntity(ctx.Entity(bookId(data.id), 'book', {
		bookid: data.id,
		title: data.title
	}));

	let allusers = ctx.runQuery('User.All');
	for (let u of allusers) {
		createUserBook(u.userid, data.id);
	}
}

function deleteBookEntity(data) {
	if (!entityExists('Book.All', bookId(data.id))) return;
	// bp.log.info("DAL delete book {0}", data.id);
	ctx.removeEntity(bookId(data.id));
	removeWhere('UserBook.All', function (e) { return sameId(e.bookid, data.id); });
	removeWhere('Loan.All', function (e) { return sameId(e.bookid, data.id); });
	removeWhere('Hold.All', function (e) { return sameId(e.bookid, data.id); });
}

function createUserEntity(data) {
	if (entityExists('User.All', userId(data.id))) return;
	// bp.log.info("DAL create user {0}", data.id);
	ctx.insertEntity(ctx.Entity(userId(data.id), 'user', {
		userid: data.id,
		name: data.name
	}));

	let allbooks = ctx.runQuery('Book.All');
	for (let b of allbooks) {
		createUserBook(data.id, b.bookid);
	}
}

function deleteUserEntity(data) {
	if (!entityExists('User.All', userId(data.id))) return;
	// bp.log.info("DAL delete user {0}", data.id);
	ctx.removeEntity(userId(data.id));
	removeWhere('UserBook.All', function (e) { return sameId(e.userid, data.id); });
	removeWhere('Loan.All', function (e) { return sameId(e.userid, data.id); });
	removeWhere('Hold.All', function (e) { return sameId(e.userid, data.id); });
}

function createLoanEntity(data) {
	if (entityExists('Loan.All', loanId(data.userId, data.bookId))) return;
	// bp.log.info("DAL create loan {0}/{1}", data.userId, data.bookId);
	ctx.insertEntity(ctx.Entity(loanId(data.userId, data.bookId), 'loan', {
		userid: data.userId,
		bookid: data.bookId
	}));
}

function deleteLoanEntity(data) {
	if (!entityExists('Loan.All', loanId(data.userId, data.bookId))) return;
	// bp.log.info("DAL delete loan {0}/{1}", data.userId, data.bookId);
	ctx.removeEntity(loanId(data.userId, data.bookId));
}

// How many holds this reader/book pair has created so far (cancelled ones included). The DAL
// keeps one never-removed 'hold-record' entity per creation, so the count is a function of the
// selected events alone and the stories can derive a hold id that never repeats (see
// holdIdFor in lib_stories.js). No query is registered over these records, so they spawn no
// live copies.
function holdsCreatedFor(userIdValue, bookIdValue) {
	return ctx.runQuery(function (e) {
		return e.type === 'hold-record' && sameId(e.userid, userIdValue) && sameId(e.bookid, bookIdValue);
	}).length;
}

function createHoldEntity(data) {
	if (entityExists('Hold.All', holdId(data.id))) return;
	// bp.log.info("DAL create hold {0} {1} {2}", data.id, data.userId, data.bookId);
	ctx.insertEntity(ctx.Entity(holdId(data.id), 'hold', {
		holdid: data.id,
		userid: data.userId,
		bookid: data.bookId
	}));
	ctx.insertEntity(ctx.Entity('hold-record:' + data.userId + ':' + data.bookId + ':' + holdsCreatedFor(data.userId, data.bookId), 'hold-record', {
		userid: data.userId,
		bookid: data.bookId
	}));
}

function deleteHoldEntity(data) {
	if (!entityExists('Hold.All', holdId(data.id))) return;
	// bp.log.info("DAL delete hold {0}", data.id);
	ctx.removeEntity(holdId(data.id));
}

// COBP registers effects by concrete event name, so this is the only place in
// the DAL that mentions transport event names. The body of each effect
// immediately delegates to the interface abstractions: an EventSet determines
// what happened, and eventData provides the transport-independent fields.
// POST and DELETE are the mutation verbs in this model; systems that use PUT,
// PATCH or other actions for state transitions need corresponding effects.
// Rejection events never update Context because their EventSets do not match.
ctx.registerEffect("POST", function (data) {
	var event = bp.Event("POST", data);
	handleInterfaceEffect(event, extractEventData(event));
});

ctx.registerEffect("DELETE", function (data) {
	var event = bp.Event("DELETE", data);
	handleInterfaceEffect(event, extractEventData(event));
});

// Update the Context model according to semantic interface events. The
// Any*Added/Any*Deleted objects are EventSets defined by the interface layer;
// they hide REST routes and expected response codes from this file.
function handleInterfaceEffect(event, eventData) {
	if (AnyBookAdded.contains(event)) createBookEntity(eventData);
	if (AnyUserAdded.contains(event)) createUserEntity(eventData);
	if (AnyLoanAdded.contains(event)) createLoanEntity(eventData);
	if (AnyHoldAdded.contains(event)) createHoldEntity(eventData);

	if (AnyBookDeleted.contains(event)) deleteBookEntity(eventData);
	if (AnyUserDeleted.contains(event)) deleteUserEntity(eventData);
	if (AnyHoldDeleted.contains(event)) deleteHoldEntity(eventData);
	if (AnyLoanDeleted.contains(event)) deleteLoanEntity(eventData);
}

//////////////////////////////////////////////////////////////////////////
// Query API exposed to stories.
//
// Stories should ask these queries what domain states are currently valid.
// Queries centralize the domain predicates that govern action eligibility.
// A Can* query represents an allowed action; a Cannot* query can expose a valid
// negative-test context. Keep these aligned with the documented business rules.
// Query results also determine the lifetime of Context-managed b-threads.
//////////////////////////////////////////////////////////////////////////

ctx.registerQuery('Book.All', function (e) {
	return e.type === 'book';
});

ctx.registerQuery('Book.CanDelete', function (e) {
	return e.type === 'book' && !hasLoanForBook(e.bookid) && !hasHoldForBook(e.bookid);
});

ctx.registerQuery('User.All', function (e) {
	return e.type === 'user';
});

ctx.registerQuery('Loan.All', function (e) {
	return e.type === 'loan';
});

ctx.registerQuery('Hold.All', function (e) {
	return e.type === 'hold';
});

ctx.registerQuery('UserBook.All', function (e) {
	return e.type === 'user-book';
});

ctx.registerQuery('User.CanDelete', function (e) {
	return e.type === 'user' && !hasLoanForUser(e.userid) && !hasHoldForUser(e.userid);
});

ctx.registerQuery('UserBook.CanCreateHold', function (e) {
	return e.type === 'user-book';
});

ctx.registerQuery('UserBook.CanCreateLoan', function (e) {
	return e.type === 'user-book' && !hasLoanForUser(e.userid) && !hasLoanForBook(e.bookid);
});

ctx.registerQuery('UserBook.CannotCreateLoan', function (e) {
	return e.type === 'user-book' && (hasLoanForUser(e.userid) || hasLoanForBook(e.bookid));
});

