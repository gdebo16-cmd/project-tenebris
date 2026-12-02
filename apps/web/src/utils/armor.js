// How much of your Endurance still counts toward your armour in this piece, in words
export const enduranceText = (cap) => (cap == null ? 'all of it' : Number(cap) === 0 ? 'none' : `up to +${cap}`);
