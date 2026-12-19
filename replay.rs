// Demonstration host. State exists only for this process.
#[path = "build/ledger.rs"]
mod ledger;

fn main() -> Result<(), String> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let usage = "usage: replay ledger BUYER MERCHANT";
    if args.len() != 3 || args[0] != "ledger" {
        return Err(usage.into());
    }
    let mut state = [0u64; 6];
    for (x, v) in state.iter_mut().zip(args.iter().skip(1)) {
        *x = v.parse().map_err(|_| usage)?;
    }
    for (n, line) in std::io::stdin().lines().enumerate() {
        let line = line.map_err(|e| e.to_string())?;
        let words: Vec<_> = line.split_whitespace().collect();
        let err = format!("invalid command on line {}", n + 1);
        let [id, op, r, a] = words.as_slice() else {
            return Err(err);
        };
        let kind = match *op {
            "pay" => 1,
            "refund" => 2,
            "close" => 3,
            _ => return Err(err),
        };
        let parse = |x: &str| x.parse::<u64>().map_err(|_| err.clone());
        let (id, r, a) = (parse(id)?, parse(r)?, parse(a)?);
        let [b, m, p, g, f, l] = state;
        let (buyer, merchant, payment, gross, refunded, last, ok) =
            ledger::step(b, m, p, g, f, l, id, kind, r, a);
        state = [buyer, merchant, payment, gross, refunded, last];
        let status = if ok == 1 { "accepted" } else { "rejected" };
        println!("{id} {status} {:?}", state);
    }
    Ok(())
}
